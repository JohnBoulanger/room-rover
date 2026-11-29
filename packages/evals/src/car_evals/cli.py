import argparse
import io
import json
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict
from itertools import islice
from pathlib import Path

from car_agent import DEFAULT_LIMITS, MAX_TOTAL_TOKENS, bedrock_model
from car_core import House
from car_sim import P_BLOCK, P_MISS, P_PHANTOM, P_TIMEOUT, Fault, read_houses
from strands.models import BedrockModel, Model
from strands.types.content import Message

from car_evals.cost import TOKENS_PER_PRICE_UNIT, price_of
from car_evals.find_again import MOVE_PROBABILITY, find_again_task
from car_evals.grader import ModelUse
from car_evals.runner import (
    BASELINES,
    DESIGNS,
    Summary,
    Trial,
    model_entrant,
    never_stop,
    run_tasks,
    summarise,
)
from car_evals.show import message_lines
from car_evals.tasks import Condition, SearchTask, make_tasks

TRAIL_DECIMALS = 3
DEFAULT_MODEL_ID = "global.anthropic.claude-haiku-5-5"
DEFAULT_MAX_COST_USD = 10.0
CONDITION_TEXT = {
    Condition.FURNITURE: "the known map has the rooms, the doors, and the furniture",
    Condition.ROOMS: "the known map has the rooms and the doors, and no furniture",
}
ON_OFF = {False: "off", True: "on"}
FAULTS_TEXT = {
    False: "off",
    True: (
        f"on (blocked drive {P_BLOCK}, timeout {P_TIMEOUT}, miss {P_MISS}, phantom {P_PHANTOM})"
    ),
}


def table(summaries: Sequence[Summary]) -> str:
    header = (
        f"{'searcher':<20} {'trials':>6} {'success':>8} {'pass^k':>7} {'SPL':>6} "
        f"{'false find':>10} {'path m':>8} {'time s':>8} {'looks':>6} {'calls':>6} "
        f"{'tokens in':>10} {'tokens out':>10} {'cost $':>8}"
    )
    rows = [
        f"{summary.searcher:<20} {summary.trials:>6} {summary.success_rate:>8.1%} "
        f"{summary.pass_k:>7.1%} {summary.spl:>6.3f} {summary.false_find_rate:>10.1%} "
        f"{summary.mean_path_m:>8.1f} {summary.mean_sim_time_s:>8.1f} {summary.mean_looks:>6.1f} "
        f"{summary.mean_model_calls:>6.1f} {summary.mean_input_tokens:>10.0f} "
        f"{summary.mean_output_tokens:>10.0f} {summary.mean_cost_usd:>8.4f}"
        for summary in summaries
    ]
    return "\n".join([header, *rows])


def error_line(trials: Sequence[Trial]) -> str:
    errors = [
        trial.model_use.search.error
        for trial in trials
        if trial.model_use is not None and trial.model_use.search.error is not None
    ]
    if not errors:
        return ""
    return f"Model trials that stopped with an error: {len(errors)}. First error: {errors[0]}\n"


def faults_line(trials: Sequence[Trial]) -> str:
    met: dict[str, dict[Fault, int]] = {}
    for trial in trials:
        counts = met.setdefault(trial.searcher, dict.fromkeys(Fault, 0))
        for fault, count in trial.faults_met.items():
            counts[fault] += count
    each_searcher = "; ".join(
        f"{searcher} {', '.join(str(count) for count in counts.values())}"
        for searcher, counts in met.items()
    )
    return f"Failures met (blocked drives, timeouts, misses, phantoms): {each_searcher}.\n"


def moved_line(trials: Sequence[Trial]) -> str:
    tasks = {trial.task for trial in trials}
    moved = sum(bool(task.moved) for task in tasks)

    def success_and_spl(group: Sequence[Trial]) -> dict[str, str]:
        return {
            summary.searcher: f"{summary.success_rate:.1%} {summary.spl:.3f}"
            for summary in summarise(group)
        }

    on_moved = success_and_spl([trial for trial in trials if trial.task.moved])
    on_kept = success_and_spl([trial for trial in trials if not trial.task.moved])
    each_searcher = "; ".join(
        f"{searcher} {on_moved.get(searcher, 'none')} and {on_kept.get(searcher, 'none')}"
        for searcher in dict.fromkeys(trial.searcher for trial in trials)
    )
    return (
        f"Moved tasks: {moved} of {len(tasks)}. Success and SPL on the moved and on the "
        f"not-moved tasks: {each_searcher}.\n"
    )


def model_cost(trials: Iterable[Trial]) -> float:
    return sum(trial.model_use.cost_usd for trial in trials if trial.model_use is not None)


def model_use_record(use: ModelUse) -> dict[str, object]:
    return {
        "stop": use.search.stop.value,
        "error": use.search.error,
        "model_calls": use.search.model_calls,
        "input_tokens": use.search.input_tokens,
        "output_tokens": use.search.output_tokens,
        "cache_read_tokens": use.search.cache_read_tokens,
        "cache_write_tokens": use.search.cache_write_tokens,
        "model_latency_s": use.search.model_latency_s,
        "cost_usd": use.cost_usd,
        "transcript": use.search.transcript,
    }


def trial_record(trial: Trial) -> dict[str, object]:
    return {
        "house_index": trial.task.house_index,
        "start": [trial.task.start.x, trial.task.start.y],
        "target_kind": trial.task.target_kind,
        "kind": trial.task.kind.value,
        "seed": trial.task.seed,
        "searcher": trial.searcher,
        "repeat": trial.repeat,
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
        "model_use": None if trial.model_use is None else model_use_record(trial.model_use),
        "faults_met": {fault.value: trial.faults_met.get(fault, 0) for fault in Fault},
        "sightings": [
            {"kind": sighting.kind, "position": [sighting.position.x, sighting.position.y]}
            for sighting in trial.memory
        ],
        "moves": [
            {
                "id": item.id,
                "kind": item.kind,
                "position": [item.position.x, item.position.y],
                "holder_id": item.holder_id,
            }
            for item in trial.task.moved
        ],
    }


def region_of(model: Model) -> str | None:
    if isinstance(model, BedrockModel):
        return str(model.client.meta.region_name)  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
    return None


def show_message(message: Message) -> None:
    sys.stdout.write("".join(f"{line}\n" for line in message_lines(message)))
    sys.stdout.flush()


def trial_count(text: str) -> int:
    count = int(text)
    if count < 1:
        msg = f"the number of trials must be 1 or more, got {count}"
        raise argparse.ArgumentTypeError(msg)
    return count


def cost_lines(
    trials: Sequence[Trial], total_tasks: int, tasks_ran: int, task_bound: float, max_cost: float
) -> str:
    cost = model_cost(trials)
    text = f"Measured model cost: US${cost:.4f}.\n"
    if tasks_ran < total_tasks:
        text += (
            f"Stopped before task {tasks_ran + 1} of {total_tasks}: the measured cost "
            f"US${cost:.4f} plus the bound of one task US${task_bound:.2f} is above "
            f"--max-cost US${max_cost:.2f}.\n"
        )
    return text


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="car_evals", description="Run the searchers on search tasks and print the results."
    )
    parser.add_argument("house_file", type=Path, help="a ProcTHOR-10K file, .jsonl or .jsonl.gz")
    parser.add_argument("--houses", type=int, default=100, help="how many houses to use")
    parser.add_argument("--tasks-per-house", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--max-tasks", type=int, help="keep only the first N tasks")
    parser.add_argument(
        "--trials", type=trial_count, default=1, help="run each task this many times"
    )
    parser.add_argument(
        "--agent",
        metavar="MODEL_ID",
        nargs="?",
        const=DEFAULT_MODEL_ID,
        help=f"also run the model agent on Amazon Bedrock (default model: {DEFAULT_MODEL_ID})",
    )
    parser.add_argument(
        "--design",
        choices=sorted(DESIGNS),
        default="loop",
        help=(
            "the agent that --agent adds: loop, where the model chooses each drive, or rated, "
            "where the model rates the furniture and code chooses each drive (default: loop)"
        ),
    )
    parser.add_argument(
        "--condition",
        type=Condition,
        choices=list(Condition),
        default=Condition.FURNITURE,
        help=(
            "what the searchers know before a search: furniture, the rooms, the doors, and the "
            "furniture, or rooms, only the rooms and the doors (default: furniture); the perfect "
            "searcher always knows each object"
        ),
    )
    parser.add_argument(
        "--faults",
        action="store_true",
        help=(
            f"add failures to the simulator: a drive is blocked one time with the probability "
            f"{P_BLOCK} or stops halfway with {P_TIMEOUT}, a look misses each target with "
            f"{P_MISS} and adds a target that is not there with {P_PHANTOM} (default: off)"
        ),
    )
    parser.add_argument(
        "--find-again",
        action="store_true",
        help=(
            "make a find-again task from each task: the nearest room first program searches for "
            "the target with no failures, and then the searchers search from where it stopped for "
            "another small thing that it saw (default: off)"
        ),
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        help=(
            "give the model agent the small things that the first search of a find-again task "
            "saw, with their positions; it needs --find-again (default: off)"
        ),
    )
    parser.add_argument(
        "--moved",
        action="store_true",
        help=(
            f"with the probability {MOVE_PROBABILITY} for each find-again task, put the things "
            "of the target kind that the first search saw on a piece of furniture in another "
            "room before the second search; it needs --find-again (default: off)"
        ),
    )
    parser.add_argument(
        "--max-cost",
        type=float,
        default=DEFAULT_MAX_COST_USD,
        help=(
            "stop the model run before a task when the measured cost plus the cost bound "
            "of one task is above this many US dollars"
        ),
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="print each message of the model agent while it runs",
    )
    parser.add_argument("--out", type=Path, help="write each trial with its trail to this file")
    return parser


def parse_options(
    parser: argparse.ArgumentParser, arguments: Sequence[str] | None
) -> argparse.Namespace:
    options = parser.parse_args(arguments)
    if options.memory and not options.find_again:
        parser.error("--memory needs --find-again: only a find-again task has an earlier search")
    if options.moved and not options.find_again:
        parser.error("--moved needs --find-again: only a find-again task has an earlier search")
    return options


def search_tasks(options: argparse.Namespace, houses: Sequence[House]) -> list[SearchTask]:
    tasks = list(
        islice(make_tasks(houses, options.tasks_per_house, options.seed), options.max_tasks)
    )
    sys.stdout.write(
        f"Condition: {options.condition}. In it, {CONDITION_TEXT[options.condition]}. "
        f"Failures: {FAULTS_TEXT[options.faults]}. Find again: {ON_OFF[options.find_again]}. "
        f"Memory: {ON_OFF[options.memory]}.\n"
    )
    if not options.find_again:
        return tasks
    again = [find_again_task(task, houses[task.house_index], moved=options.moved) for task in tasks]
    kept = [task for task in again if task is not None]
    sys.stdout.write(
        f"Find-again tasks: {len(kept)} of {len(again)}. {len(again) - len(kept)} skipped: "
        "the first search saw no other small thing that the car must drive to see again.\n"
    )
    return kept


def main(
    arguments: Sequence[str] | None = None, make_model: Callable[[str], Model] = bedrock_model
) -> None:
    parser = make_parser()
    options = parse_options(parser, arguments)
    houses = list(islice(read_houses(options.house_file), options.houses))
    tasks = search_tasks(options, houses)
    entrants = list(BASELINES)
    task_bound: float | None = None
    stop_before: Callable[[Sequence[Trial]], bool] = never_stop
    if options.agent is not None:
        try:
            price = price_of(options.agent)
        except ValueError as error:
            parser.error(str(error))
        bound = options.trials * MAX_TOTAL_TOKENS * price.output_usd / TOKENS_PER_PRICE_UNIT
        task_bound = bound
        sys.stdout.write(
            f"Model agent: {options.agent}. Cost bound of one task: {options.trials} trials x "
            f"{MAX_TOTAL_TOKENS} tokens at the output price of US${price.output_usd} for each "
            f"million tokens = US${bound:.2f}. The run stops before a task when the measured "
            f"cost plus this bound is above --max-cost US${options.max_cost:.2f}.\n"
        )
        if bound > options.max_cost:
            parser.error(
                f"the cost bound of one task US${bound:.2f} is above "
                f"--max-cost US${options.max_cost:.2f}"
            )
        on_message = None
        if options.show:
            stdout = sys.stdout
            if isinstance(stdout, io.TextIOWrapper):
                stdout.reconfigure(errors="replace")
            on_message = show_message
        model = make_model(options.agent)
        region = region_of(model)
        if region is not None:
            sys.stdout.write(f"Amazon Bedrock Region: {region}.\n")
        entrants.append(model_entrant(model, price, DEFAULT_LIMITS, on_message, options.design))
        trials_per_task = len(entrants) * options.trials

        def above_the_cap(so_far: Sequence[Trial]) -> bool:
            cost = model_cost(so_far)
            sys.stdout.flush()
            sys.stderr.write(
                f"task {len(so_far) // trials_per_task} of {len(tasks)} done, "
                f"measured model cost so far US${cost:.4f}\n"
            )
            sys.stderr.flush()
            return cost + bound > options.max_cost

        stop_before = above_the_cap
    trials = run_tasks(
        tasks,
        houses,
        entrants,
        options.trials,
        stop_before,
        condition=options.condition,
        faults=options.faults,
        memory=options.memory,
    )
    tasks_ran = len(trials) // (len(entrants) * options.trials)
    summaries = summarise(trials)
    sys.stdout.write(
        f"{tasks_ran} tasks in {len(houses)} houses, {options.trials} trials for each task\n"
        f"{table(summaries)}\n"
    )
    sys.stdout.write(faults_line(trials) if options.faults else "")
    sys.stdout.write(moved_line(trials) if options.moved else "")
    if task_bound is not None:
        sys.stdout.write(cost_lines(trials, len(tasks), tasks_ran, task_bound, options.max_cost))
    sys.stdout.write(error_line(trials))
    if options.out is not None:
        result = {
            "condition": options.condition.value,
            "faults": options.faults,
            "find_again": options.find_again,
            "memory": options.memory,
            "moved": options.moved,
            "summaries": [asdict(summary) for summary in summaries],
            "trials": [trial_record(trial) for trial in trials],
        }
        options.out.write_text(json.dumps(result), encoding="utf-8")
