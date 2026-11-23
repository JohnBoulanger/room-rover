import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from itertools import islice
from pathlib import Path

from car_sim import read_houses

from car_evals.runner import BASELINES, Summary, Trial, run_tasks, summarise
from car_evals.tasks import make_tasks

TRAIL_DECIMALS = 3


def table(summaries: Sequence[Summary]) -> str:
    header = (
        f"{'searcher':<20} {'trials':>6} {'success':>8} {'SPL':>6} {'false find':>10} "
        f"{'path m':>8} {'time s':>8} {'looks':>6}"
    )
    rows = [
        f"{summary.searcher:<20} {summary.trials:>6} {summary.success_rate:>8.1%} "
        f"{summary.spl:>6.3f} {summary.false_find_rate:>10.1%} {summary.mean_path_m:>8.1f} "
        f"{summary.mean_sim_time_s:>8.1f} {summary.mean_looks:>6.1f}"
        for summary in summaries
    ]
    return "\n".join([header, *rows])


def trial_record(trial: Trial) -> dict[str, object]:
    return {
        "house_index": trial.task.house_index,
        "start": [trial.task.start.x, trial.task.start.y],
        "target_kind": trial.task.target_kind,
        "kind": trial.task.kind.value,
        "seed": trial.task.seed,
        "searcher": trial.searcher,
        "outcome": trial.outcome.value,
        "shortest_path_m": trial.shortest_path_m,
        "path_m": trial.path_m,
        "sim_time_s": trial.sim_time_s,
        "spl": trial.spl,
        "trail": [
            [round(point.x, TRAIL_DECIMALS), round(point.y, TRAIL_DECIMALS)]
            for point in trial.trail
        ],
        "look_steps": list(trial.look_steps),
    }


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="car_evals", description="Run the baselines with no model on search tasks."
    )
    parser.add_argument("house_file", type=Path, help="a ProcTHOR-10K file, .jsonl or .jsonl.gz")
    parser.add_argument("--houses", type=int, default=100, help="how many houses to use")
    parser.add_argument("--tasks-per-house", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, help="write each trial with its trail to this file")
    options = parser.parse_args(arguments)

    houses = list(islice(read_houses(options.house_file), options.houses))
    tasks = list(make_tasks(houses, options.tasks_per_house, options.seed))
    trials = run_tasks(tasks, houses, BASELINES)
    summaries = summarise(trials)
    sys.stdout.write(f"{len(tasks)} tasks in {len(houses)} houses\n{table(summaries)}\n")
    if options.out is not None:
        result = {
            "summaries": [asdict(summary) for summary in summaries],
            "trials": [trial_record(trial) for trial in trials],
        }
        options.out.write_text(json.dumps(result), encoding="utf-8")
