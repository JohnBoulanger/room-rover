import argparse
import json
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any, Protocol

import boto3
import matplotlib.pyplot as plt
from botocore.config import Config
from report import (
    DISTANCE_BANDS_M,
    GRID,
    HEIGHT_COLORS,
    MATCH_IOU,
    MIN_PIXELS,
    SIZE_BANDS_M,
    TEXT,
    TEXT_SECONDARY,
    band_name,
    in_band,
    iou,
    read_jsonl,
    score_all,
    threshold_for,
)

WORK = Path.home() / "ai-car-perception"
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
REGION = "us-west-2"
INPUT_USD_PER_TOKEN = 1.00 / 1_000_000
OUTPUT_USD_PER_TOKEN = 5.00 / 1_000_000
CALL_BOUND_USD = 2_000 * INPUT_USD_PER_TOKEN + 10 * OUTPUT_USD_PER_TOKEN
POSITIVES_PER_CELL = 15
BOOTSTRAP_DRAWS = 10_000
NEGATIVES_PER_HEIGHT = 45
PHANTOM_CHECKS = 60
PROMPT = (
    "This photo is from the camera of a small robot in a home. Is there a {name} anywhere in "
    "the photo, even if it is small or far away? Answer with one word: yes or no."
)
CLAUDE_COLOR = "#6a4ce2"
OWL_COLOR = "#257de0"
SAME_COLOR = "#00b894"

type Record = dict[str, Any]


class Converse(Protocol):
    def converse(self, **request: object) -> Record: ...


@dataclass(frozen=True, slots=True)
class Check:
    image: str
    height: float
    kind: str
    present: bool
    distance: float | None
    size: float | None
    pixels: int


def words(kind: str) -> str:
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", kind).lower()


def all_checks(views: Path) -> Iterator[Check]:
    for look in read_jsonl(views / "views.jsonl"):
        items = look["items"]
        for frame in look["frames"]:
            for kind in look["kinds"]:
                same = [thing for thing in frame["objects"] if items[thing["id"]]["kind"] == kind]
                countable = [
                    thing
                    for thing in same
                    if items[thing["id"]]["small"] and thing["pixels"] >= MIN_PIXELS
                ]
                if countable:
                    best = max(countable, key=lambda thing: thing["pixels"])
                    item = items[best["id"]]
                    yield Check(
                        image=frame["image"],
                        height=frame["height"],
                        kind=kind,
                        present=True,
                        distance=item["distance"],
                        size=item["size"],
                        pixels=best["pixels"],
                    )
                elif not same:
                    yield Check(
                        image=frame["image"],
                        height=frame["height"],
                        kind=kind,
                        present=False,
                        distance=None,
                        size=None,
                        pixels=0,
                    )


def sample(views: Path, seed: int) -> list[Check]:
    rng = random.Random(seed)
    cells: dict[tuple[float, int], list[Check]] = defaultdict(list)
    negatives: dict[float, list[Check]] = defaultdict(list)
    for check in all_checks(views):
        if check.distance is None:
            negatives[check.height].append(check)
            continue
        band = next(
            index
            for index, (low, high) in enumerate(pairwise(DISTANCE_BANDS_M))
            if in_band(check.distance, low, high)
        )
        cells[(check.height, band)].append(check)
    chosen: list[Check] = []
    for key in sorted(cells):
        group = cells[key]
        chosen += rng.sample(group, min(POSITIVES_PER_CELL, len(group)))
    for height in sorted(negatives):
        chosen += rng.sample(negatives[height], NEGATIVES_PER_HEIGHT)
    return chosen


def owl_thresholds(views: Path) -> dict[float, float]:
    return {
        height: threshold_for(score_all(views, "owlv2", height, None).look_false)
        for height in sorted(HEIGHT_COLORS)
    }


def owl_yes(
    owl: dict[str, dict[str, float]], thresholds: dict[float, float], check: Record
) -> bool:
    return owl[check["image"]].get(check["kind"], 0.0) >= thresholds[check["height"]]


def phantoms(views: Path, seed: int) -> list[Check]:
    thresholds = owl_thresholds(views)
    owl = owl_scores(views)
    pool = [
        check
        for check in all_checks(views)
        if not check.present and owl_yes(owl, thresholds, asdict(check))
    ]
    return random.Random(seed + 1).sample(pool, PHANTOM_CHECKS)


def check_id(check: Check) -> str:
    return f"{check.image}|{check.kind}"


def ask(client: Converse, image: bytes, kind: str) -> tuple[str, int, int]:
    response = client.converse(
        modelId=MODEL_ID,
        messages=[
            {
                "role": "user",
                "content": [
                    {"image": {"format": "jpeg", "source": {"bytes": image}}},
                    {"text": PROMPT.format(name=words(kind))},
                ],
            }
        ],
        inferenceConfig={"maxTokens": 5, "temperature": 0.0},
    )
    text = "".join(
        block.get("text", "") for block in response["output"]["message"]["content"]
    ).strip()
    usage = response["usage"]
    return text, usage["inputTokens"], usage["outputTokens"]


def answer_of(text: str) -> bool | None:
    word = text.strip().strip(".!").lower()
    return True if word.startswith("yes") else False if word.startswith("no") else None


def run(args: argparse.Namespace) -> None:
    out = args.views / "claude-checks.jsonl"
    done = {record["id"] for record in read_jsonl(out)} if out.exists() else set()
    spent = sum(record["cost_usd"] for record in read_jsonl(out)) if out.exists() else 0.0
    client = boto3.client(
        "bedrock-runtime", region_name=REGION, config=Config(retries={"mode": "standard"})
    )
    checks = sample(args.views, args.seed) + phantoms(args.views, args.seed)
    with out.open("a", encoding="utf-8") as file:
        for number, check in enumerate(checks):
            if check_id(check) in done:
                continue
            if spent + CALL_BOUND_USD > args.max_cost:
                sys.stdout.write(f"Stopped before check {number}: US${spent:.4f} spent.\n")
                return
            image = (args.views / "images" / check.image).read_bytes()
            started = time.perf_counter()
            text, tokens_in, tokens_out = ask(client, image, check.kind)
            cost = tokens_in * INPUT_USD_PER_TOKEN + tokens_out * OUTPUT_USD_PER_TOKEN
            spent += cost
            record = {
                "id": check_id(check),
                **asdict(check),
                "text": text,
                "answer": answer_of(text),
                "input_tokens": tokens_in,
                "output_tokens": tokens_out,
                "cost_usd": cost,
                "seconds": round(time.perf_counter() - started, 3),
            }
            file.write(json.dumps(record) + "\n")
            file.flush()
    sys.stdout.write(f"{len(checks)} checks, US${spent:.4f} spent in all.\n")


def owl_scores(views: Path) -> dict[str, dict[str, float]]:
    best: dict[str, dict[str, float]] = {}
    for record in read_jsonl(views / "detections-owlv2.jsonl"):
        scores: dict[str, float] = {}
        for kind, value, *_ in record["boxes"]:
            scores[kind] = max(scores.get(kind, 0.0), value)
        best[record["image"]] = scores
    return best


def located_scores(views: Path, wanted: set[str]) -> dict[str, float]:
    boxes = {
        record["image"]: record["boxes"] for record in read_jsonl(views / "detections-owlv2.jsonl")
    }
    scores: dict[str, float] = {}
    for look in read_jsonl(views / "views.jsonl"):
        items = look["items"]
        for frame in look["frames"]:
            for kind in look["kinds"]:
                key = f"{frame['image']}|{kind}"
                if key not in wanted:
                    continue
                truths = [
                    thing["box"]
                    for thing in frame["objects"]
                    if items[thing["id"]]["kind"] == kind
                    and items[thing["id"]]["small"]
                    and thing["pixels"] >= MIN_PIXELS
                ]
                scores[key] = max(
                    (
                        value
                        for name, value, *box in boxes[frame["image"]]
                        if name == kind and any(iou(box, truth) >= MATCH_IOU for truth in truths)
                    ),
                    default=0.0,
                )
    return scores


def no_object_scores(views: Path, owl: dict[str, dict[str, float]]) -> dict[float, list[float]]:
    scores: dict[float, list[float]] = defaultdict(list)
    for check in all_checks(views):
        if not check.present:
            scores[check.height].append(owl[check.image].get(check.kind, 0.0))
    return {height: sorted(values, reverse=True) for height, values in scores.items()}


def threshold_at(ranked: Sequence[float], rate: float) -> float:
    allowed = int(rate * len(ranked))
    return ranked[allowed] + 1e-6 if allowed < len(ranked) else 0.0


def threshold_gap(
    present: Sequence[Record],
    absent: Sequence[Record],
    ranked: dict[float, list[float]],
    seed: int,
) -> str:
    rng = random.Random(seed)
    by_height = {
        height: [record for record in absent if record["height"] == height] for height in ranked
    }
    gaps: list[float] = []
    for _ in range(BOOTSTRAP_DRAWS):
        drawn = rng.choices(present, k=len(present))
        thresholds = {}
        for height, group in by_height.items():
            again = rng.choices(group, k=len(group))
            rate = sum(record["answer"] is True for record in again) / len(again)
            thresholds[height] = threshold_at(ranked[height], rate)
        gaps.append(
            statistics.fmean(
                int(record["box_score"] >= thresholds[record["height"]])
                - int(record["answer"] is True)
                for record in drawn
            )
        )
    gaps.sort()
    low, high = gaps[int(0.025 * BOOTSTRAP_DRAWS)], gaps[int(0.975 * BOOTSTRAP_DRAWS)]
    return f"95% bootstrap interval {100 * low:+.1f} to {100 * high:+.1f} points"


def same_false_yes(
    views: Path, owl: dict[str, dict[str, float]], records: Sequence[Record]
) -> dict[float, float]:
    ranked = no_object_scores(views, owl)
    thresholds: dict[float, float] = {}
    for height in sorted(HEIGHT_COLORS):
        asked = [r for r in records if not r["present"] and r["height"] == height]
        rate = sum(r["answer"] is True for r in asked) / len(asked)
        thresholds[height] = threshold_at(ranked[height], rate)
    return thresholds


def owl_false_yes(
    views: Path, owl: dict[str, dict[str, float]], thresholds: dict[float, float]
) -> str:
    parts = []
    for height in sorted(HEIGHT_COLORS):
        scores = [
            owl[check.image].get(check.kind, 0.0)
            for check in all_checks(views)
            if not check.present and check.height == height
        ]
        yes = sum(score >= thresholds[height] for score in scores)
        parts.append(f"{yes} of {len(scores)} ({100 * yes / len(scores):.1f}%) at {height:g} m")
    return ", ".join(parts)


def paired_gap(records: Sequence[Record], first: str, second: str, seed: int) -> str:
    gaps = [int(record[first] is True) - int(record[second] is True) for record in records]
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(gaps, k=len(gaps))) for _ in range(BOOTSTRAP_DRAWS))
    low, high = means[int(0.025 * BOOTSTRAP_DRAWS)], means[int(0.975 * BOOTSTRAP_DRAWS)]
    return (
        f"{100 * statistics.fmean(gaps):+.1f} points "
        f"(95% bootstrap interval {100 * low:+.1f} to {100 * high:+.1f})"
    )


def yes_share(records: Sequence[Record], key: str) -> str:
    if not records:
        return "none"
    yes = sum(record[key] is True for record in records)
    return f"{yes} of {len(records)} ({100 * yes / len(records):.0f}%)"


def band_rows(records: Sequence[Record], bands: Sequence[float], field: str) -> list[str]:
    rows = [
        (
            f"| {field.capitalize()} | Checks | Claude Haiku 4.5 says yes | OWLv2 says yes "
            "| OWLv2 at the false-yes rate of Claude | The same, with a box on the object |"
        ),
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for low, high in pairwise(bands):
        group = [record for record in records if in_band(record[field], low, high)]
        rows.append(
            f"| {band_name(low, high)} | {len(group)} | {yes_share(group, 'answer')} "
            f"| {yes_share(group, 'owl')} | {yes_share(group, 'owl_same')} "
            f"| {yes_share(group, 'owl_box_same')} |"
        )
    return rows


def report(args: argparse.Namespace) -> None:
    thresholds = owl_thresholds(args.views)
    owl = owl_scores(args.views)
    every = list(read_jsonl(args.views / "claude-checks.jsonl"))
    chosen = {check_id(check) for check in sample(args.views, args.seed)}
    records = [record for record in every if record["id"] in chosen]
    same = same_false_yes(args.views, owl, records)
    boxed = located_scores(args.views, {record["id"] for record in every if record["present"]})
    for record in every:
        score = owl[record["image"]].get(record["kind"], 0.0)
        record["owl"] = score >= thresholds[record["height"]]
        record["owl_same"] = score >= same[record["height"]]
        record["box_score"] = boxed.get(record["id"], 0.0)
        record["owl_box"] = record["box_score"] >= thresholds[record["height"]]
        record["owl_box_same"] = record["box_score"] >= same[record["height"]]
    present = [record for record in records if record["present"]]
    absent = [record for record in records if not record["present"]]
    unclear = [record for record in records if record["answer"] is None]
    out = [
        f"Checks: {len(records)}, {len(present)} with the object in the frame and "
        f"{len(absent)} without. Answers that were not yes or no: {len(unclear)}. "
        f"All {len(every)} calls: US${sum(record['cost_usd'] for record in every):.4f}, "
        f"{sum(record['input_tokens'] for record in every)} input tokens, median "
        f"{statistics.median(record['seconds'] for record in every):.2f} s for each call. "
        f"OWLv2 thresholds: "
        + ", ".join(f"{value:.3f} at {height:g} m" for height, value in thresholds.items())
        + ". At the false-yes rate of Claude: "
        + ", ".join(f"{value:.3f} at {height:g} m" for height, value in same.items())
        + ". OWLv2 yes on all frames without the object, at its own threshold: "
        + owl_false_yes(args.views, owl, thresholds)
        + ".",
        "",
        (
            "| Camera | Object in frame: Claude yes | OWLv2 yes "
            "| Object not in frame: Claude yes | OWLv2 yes |"
        ),
        "| --- | --- | --- | --- | --- |",
    ]
    for height in sorted(HEIGHT_COLORS):
        here = [record for record in present if record["height"] == height]
        gone = [record for record in absent if record["height"] == height]
        out.append(
            f"| {height:g} m | {yes_share(here, 'answer')} | {yes_share(here, 'owl')} "
            f"| {yes_share(gone, 'answer')} | {yes_share(gone, 'owl')} |"
        )
    out += [
        "",
        "With the object in the frame, OWLv2 at the false-yes rate of Claude minus Claude: "
        + paired_gap(present, "owl_same", "answer", args.seed)
        + ". With a box on the object (IoU 0.5 or more): "
        + yes_share(present, "owl_box_same")
        + ", minus Claude "
        + paired_gap(present, "owl_box_same", "answer", args.seed)
        + "; with the threshold set again in each draw: "
        + threshold_gap(present, absent, no_object_scores(args.views, owl), args.seed)
        + ".",
        "",
        *band_rows(present, DISTANCE_BANDS_M, "distance"),
        "",
        *band_rows(present, SIZE_BANDS_M, "size"),
        "",
    ]
    found = [record for record in records if record["present"] and record["owl"]]
    false = [record for record in every if not record["present"] and record["owl"]]
    out += [
        (
            "Claude as a second check after OWLv2 says yes, at the threshold of decision 0035: "
            f"Claude says yes for {yes_share(found, 'answer')} of the true detections "
            f"({sum(record['owl_box'] for record in found)} of them with a box on the object) "
            "and for "
            f"{yes_share(false, 'answer')} of the false detections."
        ),
        "",
    ]
    sys.stdout.write("\n".join(out) + "\n")
    if args.figure is not None:
        draw(present, absent, args.figure)


def draw(present: Sequence[Record], absent: Sequence[Record], path: Path) -> None:
    bands = list(pairwise(DISTANCE_BANDS_M))
    figure, axis = plt.subplots(figsize=(10, 5.2))
    width = 0.27
    series = (
        ("answer", "answer", CLAUDE_COLOR, "Claude Haiku 4.5"),
        ("owl", "owl", OWL_COLOR, "OWLv2 at its threshold of decision 0035"),
        (
            "owl_box_same",
            "owl_same",
            SAME_COLOR,
            "OWLv2 at the false-yes rate of Claude, with a box on the object",
        ),
    )
    for number, (key, false_key, color, label) in enumerate(series):
        shares = []
        for low, high in bands:
            group = [record for record in present if in_band(record["distance"], low, high)]
            shares.append(100 * sum(record[key] is True for record in group) / len(group))
        false_yes = 100 * sum(record[false_key] is True for record in absent) / len(absent)
        axis.bar(
            [index + (number - 1) * width for index in range(len(bands))],
            shares,
            width - 0.03,
            color=color,
            label=f"{label}: yes in {false_yes:.0f}% of frames without the object",
        )
    axis.set_xticks(range(len(bands)), [band_name(low, high) for low, high in bands])
    axis.set_ylabel("Says yes when the object is in the frame (%)", color=TEXT)
    axis.set_xlabel(
        "Distance from the camera to the object. 30 checks in each band, "
        "90 frames without the object.",
        color=TEXT_SECONDARY,
    )
    axis.set_ylim(0, 100)
    axis.grid(axis="y", color=GRID)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    axis.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=1, fontsize=9)
    figure.tight_layout()
    figure.savefig(path, dpi=110, facecolor="white")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ask Claude Haiku 4.5 if a named small object is in a rendered frame, and "
        "score the answers against the instance masks next to OWLv2."
    )
    parser.add_argument("command", choices=("run", "report"))
    parser.add_argument("--views", type=Path, default=WORK / "views")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--max-cost", type=float, default=1.0, help="stop before this US$ total")
    parser.add_argument("--figure", type=Path, default=None, help="write the picture to this PNG")
    return parser.parse_args(argv)


def main(argv: Sequence[str]) -> None:
    args = parse_args(argv)
    if args.command == "run":
        run(args)
    else:
        report(args)


if __name__ == "__main__":
    main(sys.argv[1:])
