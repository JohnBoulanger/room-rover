"""Runs the scripted demo row in house 2 of `packages/sim/tests/data/procthor_sample.jsonl`
(DeskLamp, Toaster, CreditCard, with the program with no model and the model agent) and writes
its replay to `viewer/home-replay/tests/fixtures/demo-row.json`. `uv run poe demo-replay` runs
it. A Python test fails when the export changes and the fixture is old. The TypeScript tests
read the same file.
"""

import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

import export_replay
from car_agent import DEFAULT_LIMITS, ScriptedModel, ToolCall, Turn
from car_evals import (
    PLAIN_LIST_ENTRANT,
    make_row_tasks,
    model_row_entrants,
    run_rows,
    summarise_rows,
)
from car_evals.cli import row_record
from car_evals.cost import price_of
from car_sim import (
    CAR_CAMERA_HEIGHT_M,
    DRIVE_SPACING_M,
    read_houses,
    shots_of_replay_trial,
    views_file,
    views_of_trial,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_FILE = REPO_ROOT / "packages" / "sim" / "tests" / "data" / "procthor_sample.jsonl"
FIXTURE = REPO_ROOT / "viewer" / "home-replay" / "tests" / "fixtures" / "demo-row.json"
VIEWS_FIXTURE = FIXTURE.with_name("demo-views.json")
VIEW_SIZE = (640, 360)
HOUSE_INDEX = 2
ROW = 3
SEED = 1
PRICE_MODEL = "claude-haiku-4-5"
LOOK = ToolCall("look_around", {})


def go(place: str) -> ToolCall:
    return ToolCall("go_to", {"place": place})


def name(area: str, kind: str) -> ToolCall:
    return ToolCall("name_area", {"area": area, "room_kind": kind})


def report(thing: str) -> ToolCall:
    return ToolCall("report_found", {"name": thing})


SCRIPT: list[Turn] = [
    [
        (
            "I do not know this home yet. A desk lamp usually stands on a desk in a bedroom. "
            "First I look around."
        ),
        LOOK,
    ],
    [
        (
            "Area_1 has a fridge, a counter top, and a dining table, so it is a kitchen. "
            "Area_2 has a sofa and a TV stand, so it is a living room."
        ),
        name("Area_1", "Kitchen"),
        name("Area_2", "LivingRoom"),
    ],
    [
        "No desk is in view. Frontier_2 leads east into Area_3. I drive there and look.",
        go("Frontier_2"),
        LOOK,
    ],
    [
        (
            "Area_3 has a bed, so it is a bedroom, but it has no desk. Frontier_6 leads into "
            "Area_5, the next room to the east."
        ),
        name("Area_3", "Bedroom"),
        go("Frontier_6"),
    ],
    [LOOK],
    [
        (
            "Area_5 has a bed and a desk, and the look shows DeskLamp_1. I name the room and look "
            "again to confirm."
        ),
        name("Area_5", "Bedroom"),
        LOOK,
    ],
    ["A second look returned DeskLamp_1.", report("DeskLamp_1")],
    [
        (
            "A toaster is kept on a kitchen counter. My notes show CounterTop_1 in Area_1, the "
            "kitchen."
        ),
        go("CounterTop_1"),
    ],
    [LOOK],
    ["The look shows Toaster_1. I look again to confirm.", LOOK],
    [report("Toaster_1")],
    [
        (
            "My notes already show CreditCard_1 on the kitchen counter, where the car stands now. "
            "I look to confirm it."
        ),
        LOOK,
    ],
    [LOOK],
    ["Two looks returned CreditCard_1.", report("CreditCard_1")],
]


def demo_results() -> dict[str, object]:
    houses = list(read_houses(SAMPLE_FILE))
    task = next(
        task for task in make_row_tasks(houses, 1, SEED, ROW) if task.house_index == HOUSE_INDEX
    )
    entrants = [
        PLAIN_LIST_ENTRANT,
        *model_row_entrants(ScriptedModel(SCRIPT), price_of(PRICE_MODEL), DEFAULT_LIMITS),
    ]
    trials = run_rows([task], houses, entrants)
    return {
        "row": ROW,
        "no_notes": False,
        "summaries": [asdict(summary) for summary in summarise_rows(trials)],
        "rows": [row_record(trial) for trial in trials],
    }


def demo_replay() -> str:
    houses = list(read_houses(SAMPLE_FILE))
    return json.dumps(export_replay.replay_rows(demo_results(), houses)) + "\n"


def demo_views(replay_text: str) -> str:
    house = list(read_houses(SAMPLE_FILE))[HOUSE_INDEX]
    replay = json.loads(replay_text)
    trials = [
        views_of_trial(
            number,
            trial["house_index"],
            len(trial["trail"]),
            shots_of_replay_trial(house, trial),
            DRIVE_SPACING_M,
        )
        for number, trial in enumerate(replay["trials"])
    ]
    return json.dumps(views_file(trials, *VIEW_SIZE, CAR_CAMERA_HEIGHT_M)) + "\n"


def main(arguments: Sequence[str] | None = None) -> None:
    target = Path(arguments[0]) if arguments else FIXTURE
    target.parent.mkdir(parents=True, exist_ok=True)
    replay = demo_replay()
    target.write_text(replay, encoding="utf-8", newline="\n")
    views = target.with_name(VIEWS_FIXTURE.name)
    views.write_text(demo_views(replay), encoding="utf-8", newline="\n")
    sys.stdout.write(
        f"Wrote the replay of the scripted demo row to {target}, and its shots to {views}.\n"
    )


if __name__ == "__main__":
    main(sys.argv[1:])
