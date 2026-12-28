"""`car_evals` holds the search tasks, the grader, the baselines with no model, and the eval
runner. `uv run python -m car_evals <house file>` runs the baselines and prints the results
table. `--agent` also runs the model agent on Amazon Bedrock, and that costs money. `--show`
prints each message of the model agent while it runs.

A model run needs AWS credentials in the environment. A short-term Amazon Bedrock API key in
`AWS_BEARER_TOKEN_BEDROCK` works only in the Region where it was made. Strands takes the Region
from boto3 first, which reads `AWS_DEFAULT_REGION` or the AWS config file, then from
`AWS_REGION`, then it uses `us-west-2`. The command prints the Region that it calls.
"""

import argparse
import io
import json
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from itertools import islice
from pathlib import Path

from car_agent import DEFAULT_LIMITS, MAX_TOTAL_TOKENS, bedrock_model
from car_core import House, Item
from car_sim import P_BLOCK, P_MISS, P_PHANTOM, P_TIMEOUT, Fault, read_houses
from strands.models import BedrockModel, Model
from strands.types.content import Message

from car_evals.cost import TOKENS_PER_PRICE_UNIT, Price, price_of
from car_evals.dog import make_dog_tasks
from car_evals.find_again import MOVE_PROBABILITY, find_again_task
from car_evals.grader import ModelUse
from car_evals.rows import (
    PLAIN_LIST,
    PLAIN_LIST_ENTRANT,
    FindSummary,
    FindTrial,
    RowTrial,
    make_row_tasks,
    model_row_entrants,
    rooms_named_right,
    run_rows,
    summarise_rows,
)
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
DETECTOR_TEXT = {
    None: "the 1.5 m sight rule",
    "owlv2": (
        "OWLv2 with a camera at 1 m, a chance to find each small object for each distance band, "
        f"and a phantom with {P_PHANTOM} for each look"
    ),
}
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


def error_line(uses: Iterable[ModelUse | None]) -> str:
    errors = [use.search.error for use in uses if use is not None and use.search.error is not None]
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


def row_table(summaries: Sequence[FindSummary]) -> str:
    header = (
        f"{'searcher':<22} {'find':>4} {'trials':>6} {'success':>8} {'SPL':>6} {'path m':>8} "
        f"{'best m':>7} {'looks':>6} {'calls':>6} {'cost $':>8}"
    )
    rows = [
        f"{summary.searcher:<22} {summary.number + 1:>4} {summary.trials:>6} "
        f"{summary.success_rate:>8.1%} {summary.spl:>6.3f} {summary.mean_path_m:>8.1f} "
        f"{summary.mean_shortest_path_m:>7.1f} {summary.mean_looks:>6.1f} "
        f"{summary.mean_model_calls:>6.1f} {summary.mean_cost_usd:>8.4f}"
        for summary in summaries
    ]
    return "\n".join([header, *rows])


def rooms_line(trials: Sequence[RowTrial]) -> str:
    named = "; ".join(
        f"{searcher} named {count.named} of {count.areas} areas, {count.right} of them right"
        for searcher, count in rooms_named_right(trials).items()
        if searcher != PLAIN_LIST
    )
    return f"Room kinds: {named}.\n" if named else ""


def row_cost(trials: Iterable[RowTrial]) -> float:
    return sum(
        find.model_use.cost_usd
        for trial in trials
        for find in trial.finds
        if find.model_use is not None
    )


def find_record(find: FindTrial) -> dict[str, object]:
    return {
        "number": find.number,
        "target_kind": find.target_kind,
        "outcome": find.outcome.value,
        "shortest_path_m": find.shortest_path_m,
        "path_m": find.path_m,
        "sim_time_s": find.sim_time_s,
        "looks": find.looks,
        "spl": find.spl,
        "first_step": find.first_step,
        "model_use": None if find.model_use is None else model_use_record(find.model_use),
    }


def added_record(item: Item) -> dict[str, object]:
    return {
        "id": item.id,
        "kind": item.kind,
        "position": [item.position.x, item.position.y],
        "height": item.height,
        "room_id": item.room_id,
        "holder_id": item.holder_id,
    }


def row_record(trial: RowTrial) -> dict[str, object]:
    return {
        "house_index": trial.task.house_index,
        "start": [trial.task.start.x, trial.task.start.y],
        "targets": list(trial.task.targets),
        "added": [added_record(item) for item in trial.task.added],
        "seed": trial.task.seed,
        "searcher": trial.searcher,
        "repeat": trial.repeat,
        "trail": [
            [round(point.x, TRAIL_DECIMALS), round(point.y, TRAIL_DECIMALS)]
            for point in trial.trail
        ],
        "look_steps": list(trial.look_steps),
        "scans": [
            [
                scan.trail_index,
                [list(cell) for cell in scan.cells],
                [[list(cell) for cell in wall] for wall in scan.walls],
            ]
            for scan in trial.scans
        ],
        "areas": [
            {"area_id": area.area_id, "room_kind": area.room_kind, "given_kind": area.given_kind}
            for area in trial.areas
        ],
        "finds": [find_record(find) for find in trial.finds],
    }


def run_row_mode(
    options: argparse.Namespace,
    parser: argparse.ArgumentParser,
    houses: Sequence[House],
    make_model: Callable[[str], Model],
) -> None:
    made = (
        make_dog_tasks(houses, options.seed)
        if options.dog
        else make_row_tasks(houses, options.tasks_per_house, options.seed, options.row)
    )
    tasks = list(islice(made, options.max_tasks))
    sys.stdout.write(
        f"Unknown home: each task is a row of {options.row} targets, one after the other, in a "
        "home that the searchers do not know at the start. The car keeps its map between the "
        f"finds of a row. The model agent with no notes: {ON_OFF[options.no_notes]}. "
        f"Detector: {DETECTOR_TEXT[options.detector]}.\n"
    )
    entrants = [PLAIN_LIST_ENTRANT]
    row_bound: float | None = None
    stop_before: Callable[[Sequence[RowTrial]], bool] = never_stop
    if options.agent is not None:
        agents = 2 if options.no_notes else 1
        setup = set_up_model(
            options,
            parser,
            make_model,
            searches=agents * options.trials * options.row,
            searches_text=f"{agents} model agents x {options.trials} trials x {options.row} finds",
            unit="row",
        )
        row_bound = setup.bound
        entrants.extend(
            model_row_entrants(
                setup.model,
                setup.price,
                DEFAULT_LIMITS,
                setup.on_message,
                no_notes=options.no_notes,
                detector=options.detector is not None,
            )
        )
        trials_per_row = len(entrants) * options.trials
        stop_before = stop_above_the_cap(
            row_cost,
            lambda so_far: f"row {len(so_far) // trials_per_row} of {len(tasks)}",
            setup.bound,
            options.max_cost,
        )
    trials = run_rows(
        tasks,
        houses,
        entrants,
        options.trials,
        stop_before,
        detector=options.detector is not None,
    )
    rows_ran = len(trials) // (len(entrants) * options.trials)
    summaries = summarise_rows(trials)
    sys.stdout.write(
        f"{rows_ran} rows in {len(houses)} houses, {options.trials} trials for each row\n"
        f"{row_table(summaries)}\n"
    )
    sys.stdout.write(rooms_line(trials))
    if row_bound is not None:
        sys.stdout.write(
            cost_lines(
                row_cost(trials), len(tasks), rows_ran, row_bound, options.max_cost, unit="row"
            )
        )
    sys.stdout.write(error_line(find.model_use for trial in trials for find in trial.finds))
    if options.out is not None:
        result = {
            "row": options.row,
            "no_notes": options.no_notes,
            "detector": options.detector,
            "summaries": [asdict(summary) for summary in summaries],
            "rows": [row_record(trial) for trial in trials],
        }
        options.out.write_text(json.dumps(result), encoding="utf-8")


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


def row_length(text: str) -> int:
    length = int(text)
    if length < 1:
        msg = f"a row must have 1 target or more, got {length}"
        raise argparse.ArgumentTypeError(msg)
    return length


def cost_lines(  # noqa: PLR0913
    cost: float,
    total_tasks: int,
    tasks_ran: int,
    task_bound: float,
    max_cost: float,
    *,
    unit: str = "task",
) -> str:
    text = f"Measured model cost: US${cost:.4f}.\n"
    if tasks_ran < total_tasks:
        text += (
            f"Stopped before {unit} {tasks_ran + 1} of {total_tasks}: the measured cost "
            f"US${cost:.4f} plus the bound of one {unit} US${task_bound:.2f} is above "
            f"--max-cost US${max_cost:.2f}.\n"
        )
    return text


@dataclass(frozen=True, slots=True)
class ModelSetup:
    model: Model
    price: Price
    bound: float
    on_message: Callable[[Message], None] | None


def set_up_model(  # noqa: PLR0913
    options: argparse.Namespace,
    parser: argparse.ArgumentParser,
    make_model: Callable[[str], Model],
    *,
    searches: int,
    searches_text: str,
    unit: str,
) -> ModelSetup:
    try:
        price = price_of(options.agent)
    except ValueError as error:
        parser.error(str(error))
    bound = searches * MAX_TOTAL_TOKENS * price.output_usd / TOKENS_PER_PRICE_UNIT
    sys.stdout.write(
        f"Model agent: {options.agent}. Cost bound of one {unit}: {searches_text} x "
        f"{MAX_TOTAL_TOKENS} tokens at the output price of US${price.output_usd} for each "
        f"million tokens = US${bound:.2f}. The run stops before a {unit} when the measured "
        f"cost plus this bound is above --max-cost US${options.max_cost:.2f}.\n"
    )
    if bound > options.max_cost:
        parser.error(
            f"the cost bound of one {unit} US${bound:.2f} is above "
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
    return ModelSetup(model, price, bound, on_message)


def stop_above_the_cap[T](
    cost_of: Callable[[Sequence[T]], float],
    progress: Callable[[Sequence[T]], str],
    bound: float,
    max_cost: float,
) -> Callable[[Sequence[T]], bool]:
    def above_the_cap(so_far: Sequence[T]) -> bool:
        cost = cost_of(so_far)
        sys.stdout.flush()
        sys.stderr.write(f"{progress(so_far)} done, measured model cost so far US${cost:.4f}\n")
        sys.stderr.flush()
        return cost + bound > max_cost

    return above_the_cap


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
        "--detector",
        choices=sorted(set(DETECTOR_TEXT) - {None}),
        help=(
            "replace the 1.5 m sight rule for small objects with the detector measured in "
            "decision 0035: owlv2 finds each small object with a chance for its distance band, "
            "the same from the same cell, and adds a phantom target with the probability "
            f"{P_PHANTOM} for each look; with --faults, it replaces their misses and phantoms "
            "(default: the 1.5 m rule)"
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
        "--row",
        type=row_length,
        metavar="LENGTH",
        help=(
            "make each task a row of LENGTH targets in a home that the searchers do not know at "
            "the start: the car maps the home while it drives and keeps the map for the next "
            "target of the row (default: off)"
        ),
    )
    parser.add_argument(
        "--dog",
        action="store_true",
        help=(
            "hide a dog under a table in another room than the start, and make each task a row "
            "of 1 in a home that the searchers do not know: find the dog (default: off)"
        ),
    )
    parser.add_argument(
        "--no-notes",
        action="store_true",
        help=(
            "also run the model agent with no notes: in each find after the first, it knows the "
            "map of the car but not the names of the areas or the things that it saw; it needs "
            "--row and --agent (default: off)"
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
    if options.no_notes and (options.row is None or options.agent is None):
        parser.error("--no-notes needs --row and --agent: only the model agent keeps notes")
    if options.dog:
        if options.detector is not None:
            parser.error(
                "--dog does not work with --detector: the detector was measured on small objects, "
                "not on a dog"
            )
        if options.row not in {None, 1}:
            parser.error("--dog makes each task a row of 1: leave out --row or give --row 1")
        options.row = 1
    if options.row is not None:
        others = {
            "--condition rooms": options.condition is Condition.ROOMS,
            "--faults": options.faults,
            "--find-again": options.find_again,
            "--design rated": options.design == "rated",
        }
        taken = [name for name, used in others.items() if used]
        if taken:
            parser.error(
                f"--row does not work with {', '.join(taken)}: an unknown home has no map at the "
                "start, and its failures and rated agent are not built yet"
            )
    return options


def search_tasks(options: argparse.Namespace, houses: Sequence[House]) -> list[SearchTask]:
    tasks = list(
        islice(make_tasks(houses, options.tasks_per_house, options.seed), options.max_tasks)
    )
    sys.stdout.write(
        f"Condition: {options.condition}. In it, {CONDITION_TEXT[options.condition]}. "
        f"Failures: {FAULTS_TEXT[options.faults]}. Find again: {ON_OFF[options.find_again]}. "
        f"Memory: {ON_OFF[options.memory]}. Detector: {DETECTOR_TEXT[options.detector]}.\n"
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
    if options.row is not None:
        run_row_mode(options, parser, houses, make_model)
        return
    tasks = search_tasks(options, houses)
    entrants = list(BASELINES)
    task_bound: float | None = None
    stop_before: Callable[[Sequence[Trial]], bool] = never_stop
    if options.agent is not None:
        setup = set_up_model(
            options,
            parser,
            make_model,
            searches=options.trials,
            searches_text=f"{options.trials} trials",
            unit="task",
        )
        task_bound = setup.bound
        entrants.append(
            model_entrant(
                setup.model,
                setup.price,
                DEFAULT_LIMITS,
                setup.on_message,
                options.design,
                detector=options.detector is not None,
            )
        )
        trials_per_task = len(entrants) * options.trials
        stop_before = stop_above_the_cap(
            model_cost,
            lambda so_far: f"task {len(so_far) // trials_per_task} of {len(tasks)}",
            setup.bound,
            options.max_cost,
        )
    trials = run_tasks(
        tasks,
        houses,
        entrants,
        options.trials,
        stop_before,
        condition=options.condition,
        faults=options.faults,
        memory=options.memory,
        detector=options.detector is not None,
    )
    tasks_ran = len(trials) // (len(entrants) * options.trials)
    summaries = summarise(trials)
    sys.stdout.write(
        f"{tasks_ran} tasks in {len(houses)} houses, {options.trials} trials for each task\n"
        f"{table(summaries)}\n"
    )
    sys.stdout.write(faults_line(trials) if options.faults or options.detector else "")
    sys.stdout.write(moved_line(trials) if options.moved else "")
    if task_bound is not None:
        sys.stdout.write(
            cost_lines(model_cost(trials), len(tasks), tasks_ran, task_bound, options.max_cost)
        )
    sys.stdout.write(error_line(trial.model_use for trial in trials))
    if options.out is not None:
        result = {
            "condition": options.condition.value,
            "faults": options.faults,
            "detector": options.detector,
            "find_again": options.find_again,
            "memory": options.memory,
            "moved": options.moved,
            "summaries": [asdict(summary) for summary in summaries],
            "trials": [trial_record(trial) for trial in trials],
        }
        options.out.write_text(json.dumps(result), encoding="utf-8")
