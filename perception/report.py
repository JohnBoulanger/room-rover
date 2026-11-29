import argparse
import json
import statistics
import sys
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.axes import Axes
from PIL import Image

WORK = Path.home() / "ai-car-perception"
MIN_PIXELS = 20
MATCH_IOU = 0.5
PHANTOM_RATE = 0.05
HOUSE_WORLD_RANGE_M = 1.5
DISTANCE_BANDS_M = (0.0, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, float("inf"))
SIZE_BANDS_M = (0.0, 0.1, 0.2, 0.4, float("inf"))
PLOT_STEP_M = 0.5
PLOT_END_M = 8.0
HEIGHT_COLORS = {0.3: "#f47230", 1.0: "#257de0"}
TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
FOUND_COLOR = "#00b894"
MISSED_COLOR = "#f2a600"

type Record = dict[str, Any]
type LookKey = tuple[int, int, float]


@dataclass(slots=True)
class FrameScore:
    best: dict[str, float] = field(default_factory=dict)
    false_scores: dict[str, float] = field(default_factory=dict)
    statuses: list[tuple[float, bool]] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Target:
    look: LookKey
    item_id: str
    kind: str
    distance: float
    size: float
    pixels: int
    score: float


def iou(first: Sequence[float], second: Sequence[float]) -> float:
    width = min(first[2], second[2]) - max(first[0], second[0])
    height = min(first[3], second[3]) - max(first[1], second[1])
    if width <= 0 or height <= 0:
        return 0.0
    overlap = width * height
    area = (first[2] - first[0]) * (first[3] - first[1])
    other = (second[2] - second[0]) * (second[3] - second[1])
    return overlap / (area + other - overlap)


def score_frame(frame: Record, items: Record, boxes: list[list[Any]]) -> FrameScore:
    score = FrameScore()
    countable = {
        thing["id"]: thing["box"]
        for thing in frame["objects"]
        if items[thing["id"]]["small"] and thing["pixels"] >= MIN_PIXELS
    }
    ignored = [thing["box"] for thing in frame["objects"] if thing["id"] not in countable]
    for kind, value, *box in sorted(boxes, key=lambda detection: -detection[1]):
        candidates = [
            (iou(box, truth), item_id)
            for item_id, truth in countable.items()
            if items[item_id]["kind"] == kind and item_id not in score.best
        ]
        overlap, item_id = max(candidates, default=(0.0, ""))
        if overlap >= MATCH_IOU:
            score.best[item_id] = value
            score.statuses.append((value, True))
            continue
        same_kind = [
            thing["box"] for thing in frame["objects"] if items[thing["id"]]["kind"] == kind
        ]
        if any(iou(box, truth) >= MATCH_IOU for truth in [*same_kind, *ignored]):
            continue
        score.false_scores[kind] = max(score.false_scores.get(kind, 0.0), value)
        score.statuses.append((value, False))
    return score


@dataclass(slots=True)
class Results:
    targets: list[Target] = field(default_factory=list)
    frame_targets: list[Target] = field(default_factory=list)
    look_false: list[float] = field(default_factory=list)
    statuses: list[tuple[float, bool]] = field(default_factory=list)
    frames: int = 0
    milliseconds: list[float] = field(default_factory=list)
    pass_milliseconds: list[float] = field(default_factory=list)


def read_jsonl(path: Path) -> Iterator[Record]:
    with path.open(encoding="utf-8") as file:
        yield from (json.loads(line) for line in file)


def score_look(
    look: Record, height: float, detections: dict[str, Record], results: Results
) -> None:
    key = (look["house"], look["look"], height)
    items = look["items"]
    best: dict[str, float] = defaultdict(float)
    pixels: dict[str, int] = defaultdict(int)
    false_scores: dict[str, float] = defaultdict(float)
    for frame in look["frames"]:
        if frame["height"] != height:
            continue
        detection = detections[frame["image"]]
        frame_score = score_frame(frame, items, detection["boxes"])
        results.frames += 1
        results.milliseconds.append(detection["ms"])
        results.pass_milliseconds.append(detection["ms"] / detection["passes"])
        results.statuses.extend(frame_score.statuses)
        for kind, value in frame_score.false_scores.items():
            false_scores[kind] = max(false_scores[kind], value)
        for thing in frame["objects"]:
            item = items[thing["id"]]
            pixels[thing["id"]] = max(pixels[thing["id"]], thing["pixels"])
            best[thing["id"]] = max(best[thing["id"]], frame_score.best.get(thing["id"], 0.0))
            if item["small"] and thing["pixels"] >= MIN_PIXELS:
                results.frame_targets.append(
                    Target(
                        key,
                        thing["id"],
                        item["kind"],
                        item["distance"],
                        item["size"],
                        thing["pixels"],
                        frame_score.best.get(thing["id"], 0.0),
                    )
                )
    results.look_false.extend(false_scores[kind] for kind in look["kinds"])
    results.targets.extend(
        Target(
            key,
            item_id,
            item["kind"],
            item["distance"],
            item["size"],
            pixels[item_id],
            best[item_id],
        )
        for item_id, item in items.items()
        if item["clear_line"]
    )


def score_all(views: Path, detector: str, height: float, houses: int | None) -> Results:
    detections = {
        record["image"]: record for record in read_jsonl(views / f"detections-{detector}.jsonl")
    }
    results = Results()
    for look in read_jsonl(views / "views.jsonl"):
        if houses is not None and look["house"] >= houses:
            break
        score_look(look, height, detections, results)
    return results


def threshold_for(look_false: list[float]) -> float:
    ranked = sorted(look_false, reverse=True)
    allowed = int(PHANTOM_RATE * len(ranked))
    return ranked[allowed] + 1e-6 if allowed < len(ranked) else 0.0


def average_precision(statuses: list[tuple[float, bool]], truths: int) -> float:
    found = 0
    precision_at_hits: list[float] = []
    for rank, (_, hit) in enumerate(sorted(statuses, key=lambda status: -status[0]), start=1):
        if hit:
            found += 1
            precision_at_hits.append(found / rank)
    envelope = 0.0
    for index in range(len(precision_at_hits) - 1, -1, -1):
        envelope = max(envelope, precision_at_hits[index])
        precision_at_hits[index] = envelope
    return sum(precision_at_hits) / truths if truths else 0.0


def share(part: int, whole: int) -> str:
    return f"{part} of {whole} ({100 * part / whole:.0f}%)" if whole else "none"


def band_name(low: float, high: float) -> str:
    return f"{low:g} m or more" if high == float("inf") else f"{low:g} to {high:g} m"


def in_band(value: float, low: float, high: float) -> bool:
    return low <= value < high


def bakeoff_row(detector: str, views: Path, houses: int | None) -> str:
    cells: list[str] = []
    milliseconds: list[float] = []
    pass_milliseconds: list[float] = []
    for height in sorted(HEIGHT_COLORS):
        results = score_all(views, detector, height, houses)
        threshold = threshold_for(results.look_false)
        near = [t for t in results.targets if t.distance < HOUSE_WORLD_RANGE_M]
        far = [t for t in results.targets if in_band(t.distance, HOUSE_WORLD_RANGE_M, 3.0)]
        ap = average_precision(results.statuses, len(results.frame_targets))
        cells += [
            f"{ap:.3f}",
            f"{threshold:.3f}",
            f"{100 * sum(t.score >= threshold for t in near) / len(near):.0f}%",
            f"{100 * sum(t.score >= threshold for t in far) / len(far):.0f}%",
        ]
        milliseconds += results.milliseconds
        pass_milliseconds += results.pass_milliseconds
    cells.append(f"{statistics.median(milliseconds):.0f}")
    cells.append(f"{statistics.median(pass_milliseconds):.0f}")
    return f"| {detector} | " + " | ".join(cells) + " |"


def band_table(
    results: Results, threshold: float, bands: Sequence[float], attribute: str
) -> list[str]:
    lines = [
        (
            "| Band | Items with no wall on the line | In view (20 px or more) "
            "| Found by the detector | Found, of the items in view |"
        ),
        "| --- | --- | --- | --- | --- |",
    ]
    for low, high in pairwise(bands):
        group = [t for t in results.targets if in_band(getattr(t, attribute), low, high)]
        seen = [t for t in group if t.pixels >= MIN_PIXELS]
        found = [t for t in group if t.score >= threshold]
        lines.append(
            f"| {band_name(low, high)} | {len(group)} | {share(len(seen), len(group))} | "
            f"{share(len(found), len(group))} | {share(len(found), len(seen))} |"
        )
    return lines


def found_curve(results: Results, threshold: float) -> tuple[list[float], list[float]]:
    centres: list[float] = []
    rates: list[float] = []
    low = 0.0
    while low < PLOT_END_M:
        group = [t for t in results.targets if in_band(t.distance, low, low + PLOT_STEP_M)]
        if group:
            centres.append(low + PLOT_STEP_M / 2)
            rates.append(sum(t.score >= threshold for t in group) / len(group))
        low += PLOT_STEP_M
    return centres, rates


def box_patch(box: Sequence[float], color: str, style: str) -> patches.Rectangle:
    x0, y0, x1, y1 = box
    return patches.Rectangle(
        (x0, y0), x1 - x0, y1 - y0, fill=False, linewidth=2, edgecolor=color, linestyle=style
    )


def draw_frame(axis: Axes, views: Path, detector: str, image: str, threshold: float) -> None:
    look = next(
        r
        for r in read_jsonl(views / "views.jsonl")
        if any(f["image"] == image for f in r["frames"])
    )
    frame = next(f for f in look["frames"] if f["image"] == image)
    detection = next(
        r for r in read_jsonl(views / f"detections-{detector}.jsonl") if r["image"] == image
    )
    found = score_frame(frame, look["items"], detection["boxes"]).best
    axis.imshow(Image.open(views / "images" / image))
    for thing in frame["objects"]:
        item = look["items"][thing["id"]]
        if (
            item["small"]
            and thing["pixels"] >= MIN_PIXELS
            and found.get(thing["id"], 0) < threshold
        ):
            axis.add_patch(box_patch(thing["box"], MISSED_COLOR, "--"))
    for kind, value, *box in detection["boxes"]:
        if value < threshold:
            continue
        axis.add_patch(box_patch(box, FOUND_COLOR, "-"))
        axis.text(
            box[0],
            box[1] - 6,
            f"{kind} {value:.2f}",
            color="white",
            fontsize=9,
            bbox={"facecolor": TEXT, "alpha": 0.75, "pad": 1.5, "edgecolor": "none"},
        )
    axis.set_axis_off()
    axis.set_title(
        f"{detector}, camera at 1 m. Solid: boxes with a score of {threshold:.2f} or more. "
        "Dashed: small objects in view that it missed.",
        color=TEXT,
        fontsize=10,
        loc="left",
    )


def draw_curve(axis: Axes, curves: dict[float, tuple[list[float], list[float]]]) -> None:
    axis.step(
        [0, HOUSE_WORLD_RANGE_M, HOUSE_WORLD_RANGE_M, PLOT_END_M],
        [1, 1, 0, 0],
        where="post",
        color=TEXT_SECONDARY,
        linestyle="--",
        linewidth=2,
        label="house world rule (1.5 m)",
    )
    for height, (centres, rates) in sorted(curves.items()):
        axis.plot(
            centres,
            rates,
            color=HEIGHT_COLORS[height],
            linewidth=2,
            marker="o",
            markersize=5,
            label=f"camera at {height:g} m",
        )
    axis.set_xlim(0, PLOT_END_M)
    axis.set_ylim(0, 1.05)
    axis.set_xlabel("distance from the camera to the object centre (m)", color=TEXT)
    axis.set_ylabel("share of objects that one look finds", color=TEXT)
    axis.grid(color=GRID, linewidth=1)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    axis.tick_params(colors=TEXT_SECONDARY)
    axis.legend(frameon=False, fontsize=9, loc="upper right")
    axis.set_title(
        "A look of four frames, small objects with no wall on the line",
        color=TEXT,
        fontsize=11,
        loc="left",
    )


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score the detections of detect.py against the instance masks of "
        "render_views.py, and print the tables in Markdown."
    )
    parser.add_argument(
        "detectors", nargs="+", help="detector names; the first one gets the full tables"
    )
    parser.add_argument("--views", type=Path, default=WORK / "views")
    parser.add_argument("--houses", type=int, default=None, help="only the first N houses")
    parser.add_argument(
        "--figure", type=Path, default=None, help="write the picture to this PNG file"
    )
    parser.add_argument(
        "--frame", default=None, help="the image of the picture, for example h0003_l04_t1_100cm.jpg"
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str]) -> None:
    args = parse_args(argv)
    out: list[str] = []
    if len(args.detectors) > 1:
        heights = " | ".join(
            f"AP50 {h:g} m | threshold {h:g} m | found under 1.5 m, {h:g} m "
            f"| found 1.5 to 3 m, {h:g} m"
            for h in sorted(HEIGHT_COLORS)
        )
        out += [
            f"| Detector | {heights} | median ms per frame | median ms per pass |",
            "|" + " --- |" * 11,
        ]
        out += [bakeoff_row(detector, args.views, args.houses) for detector in args.detectors]
        out.append("")
    chosen = args.detectors[0]
    curves: dict[float, tuple[list[float], list[float]]] = {}
    thresholds: dict[float, float] = {}
    for height in sorted(HEIGHT_COLORS):
        results = score_all(args.views, chosen, height, args.houses)
        threshold = threshold_for(results.look_false)
        thresholds[height] = threshold
        curves[height] = found_curve(results, threshold)
        looks = len({t.look for t in results.targets})
        false_looks = sum(value >= threshold for value in results.look_false)
        summary = (
            f"{chosen}, camera at {height:g} m: {results.frames} frames, {looks} looks, threshold "
            f"{threshold:.3f}, looks with a false detection of the asked kind: "
            f"{share(false_looks, len(results.look_false))}."
        )
        out += [
            summary,
            "",
            *band_table(results, threshold, DISTANCE_BANDS_M, "distance"),
            "",
            *band_table(results, threshold, SIZE_BANDS_M, "size"),
            "",
        ]
    sys.stdout.write("\n".join(out) + "\n")
    if args.figure is not None and args.frame is not None:
        figure, (top, bottom) = plt.subplots(2, 1, figsize=(10, 11.5), height_ratios=(1, 0.9))
        draw_frame(top, args.views, chosen, args.frame, thresholds[1.0])
        draw_curve(bottom, curves)
        figure.tight_layout()
        figure.savefig(args.figure, dpi=110, facecolor="white")


if __name__ == "__main__":
    main(sys.argv[1:])
