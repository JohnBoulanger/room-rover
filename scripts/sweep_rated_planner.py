import argparse
import json
import random
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path
from typing import Any, cast

from car_agent import FLOOR, K_M, ScriptedModel, ToolCall, rated_search
from car_core import Car, House, Point2D
from car_evals import (
    RATED_AGENT,
    Condition,
    Entrant,
    HomeMap,
    Report,
    SearchTask,
    TaskKind,
    Trial,
    run_task,
    summarise,
)
from car_sim import read_houses

K_VALUES_M = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
FLOORS = (0.0, 0.25, 0.5, 1.0, 2.0)
RATINGS_ONLY_K_M = 1e9

type Record = dict[str, Any]


@dataclass(frozen=True, slots=True)
class Setting:
    name: str
    floor: float
    k_m: float
    use_ratings: bool = True


def setting_name(k_m: float, floor: float) -> str:
    return f"K {k_m:g} m, FLOOR {floor:g}"


SETTINGS = (
    *(Setting(setting_name(k_m, floor), floor, k_m) for k_m in K_VALUES_M for floor in FLOORS),
    Setting("ratings only", FLOOR, RATINGS_ONLY_K_M),
    Setting("distance only", FLOOR, K_M, use_ratings=False),
)


def recorded_ratings(transcript: Sequence[Record]) -> dict[str, int] | None:
    blocks = [block for message in transcript for block in message["content"]]
    succeeded = {
        block["toolResult"]["toolUseId"]
        for block in blocks
        if "toolResult" in block and block["toolResult"]["status"] == "success"
    }
    given = [
        cast("dict[str, int]", block["toolUse"]["input"]["ratings"])
        for block in blocks
        if "toolUse" in block
        and block["toolUse"]["name"] == "give_ratings"
        and block["toolUse"]["toolUseId"] in succeeded
    ]
    return given[-1] if given else None


def replay(setting: Setting, ratings: dict[str, int]) -> Entrant:
    given = ratings if setting.use_ratings else {}

    def search(car: Car, home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
        model = ScriptedModel([[ToolCall("give_ratings", {"ratings": given})]])
        result = rated_search(
            car, home.house, target_kind, model, floor=setting.floor, k_m=setting.k_m
        )
        return Report(result.found)

    return Entrant(setting.name, search)


def task_of(record: Record) -> SearchTask:
    return SearchTask(
        record["house_index"],
        Point2D(*record["start"]),
        record["target_kind"],
        TaskKind(record["kind"]),
        record["seed"],
    )


def rated_records(results: Record) -> list[Record]:
    return [record for record in results["trials"] if record["searcher"] == RATED_AGENT]


def read_the_houses(house_file: Path, results: Record) -> list[House]:
    last = max(record["house_index"] for record in rated_records(results))
    return list(islice(read_houses(house_file), last + 1))


def replays(results: Record, houses: Sequence[House], settings: Sequence[Setting]) -> list[Trial]:
    trials: list[Trial] = []
    condition = Condition(results.get("condition", Condition.FURNITURE))
    for record in rated_records(results):
        ratings = recorded_ratings(record["model_use"]["transcript"])
        if ratings is None:
            continue
        task = task_of(record)
        entrants = [replay(setting, ratings) for setting in settings]
        trials.extend(run_task(task, houses[task.house_index], entrants, condition=condition))
    return trials


def table(results: Record, trials: Sequence[Trial], settings: Sequence[Setting]) -> str:
    run = [summary for summary in results["summaries"] if summary["searcher"] == RATED_AGENT]
    replayed = len(trials) // len(settings)
    lines = [f"{len(rated_records(results))} rated trials in the file, {replayed} replayed."]
    lines.extend(
        f"The run: SPL {summary['spl']:.3f}, mean path {summary['mean_path_m']:.1f} m, "
        f"with K {K_M:g} m and FLOOR {FLOOR:g}."
        for summary in run
    )
    lines.append(f"{'setting':<24} {'success':>8} {'SPL':>6} {'path m':>8}")
    lines.extend(
        f"{summary.searcher:<24} {summary.success_rate:>8.1%} {summary.spl:>6.3f} "
        f"{summary.mean_path_m:>8.1f}"
        for summary in summarise(trials)
    )
    return "\n".join(lines)


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Replay the ratings of a --design rated run with other values of K and FLOOR, "
            "and print the mean SPL and the mean path of each pair. It calls no model."
        )
    )
    parser.add_argument("house_file", type=Path, help="the house file of the run")
    parser.add_argument("results", type=Path, help="the --out file of the run")
    options = parser.parse_args(arguments)
    results = cast("Record", json.loads(options.results.read_text(encoding="utf-8")))
    if not rated_records(results):
        parser.error(f"{options.results} has no trial of the {RATED_AGENT}")
    if results.get("faults", False):
        parser.error(f"{options.results} is a --faults run, and the sweep replays no failures")
    if results.get("memory", False):
        parser.error(f"{options.results} is a --memory run, and the sweep replays no memory")
    if results.get("moved", False):
        parser.error(f"{options.results} is a --moved run, and the sweep replays no moved objects")
    houses = read_the_houses(options.house_file, results)
    trials = replays(results, houses, SETTINGS)
    sys.stdout.write(f"{table(results, trials, SETTINGS)}\n")


if __name__ == "__main__":
    main()
