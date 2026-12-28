"""One run of the race demo (decision 0047): the explore agent searches the demo home for the dog,
and `record_search` keeps what the app needs to play that search again.

- `model`: the id of the model that searched.
- `trail`: each cell centre that the car stood on, in metres.
- `steps`: each message of the model, with its words, its tool calls, and the `trail_index` where
  the car stood when the message came.
- `looks`: the `trail_index` of each look.
- `scans`: the cells that each lidar scan added to the map. A cell is one number: its row times
  the cells in one row of the home, plus its column.
- `found_at`: the `trail_index` of the report, or null when the search ended without the dog. The
  trail after it is not a choice of the model: code sends the car to the dog that it reported.
"""

from collections.abc import Callable
from typing import Any, TypedDict

from car_agent import DEFAULT_LIMITS, HomeNotes, Stop, explore
from car_agent.search import HARNESS_END
from car_core import Metres, Pose2D
from car_sim import MappingWorld
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_evals.cost import Price
from car_evals.demo_home import DemoHome, HidingPlace, with_dog
from car_evals.dog import DOG_KIND

DRIVE_TIMEOUT_S = 600.0
AT_THE_DOG_M: Metres = 1.0


class CallRecord(TypedDict):
    tool: str
    input: dict[str, Any]


class StepRecord(TypedDict):
    trail_index: int
    say: str
    calls: list[CallRecord]


class ScanRecord(TypedDict):
    trail_index: int
    cells: list[int]


class DemoRun(TypedDict):
    id: str
    label: str
    model: str
    dog: tuple[Metres, Metres]
    outcome: str
    found_at: int | None
    model_calls: int
    cost_usd: float
    trail: list[tuple[Metres, Metres]]
    looks: list[int]
    steps: list[StepRecord]
    scans: list[ScanRecord]


def step_of(message: Message, trail_index: int) -> StepRecord:
    said = [
        block["text"].strip()
        for block in message["content"]
        if "text" in block and block["text"] != HARNESS_END
    ]
    calls = [
        CallRecord(tool=block["toolUse"]["name"], input=block["toolUse"]["input"])
        for block in message["content"]
        if "toolUse" in block
    ]
    return StepRecord(trail_index=trail_index, say="\n".join(said), calls=calls)


def record_search(  # noqa: PLR0913
    home: DemoHome,
    place: HidingPlace,
    model: Model,
    model_id: str,
    price: Price,
    *,
    limits: Limits = DEFAULT_LIMITS,
    on_message: Callable[[Message], None] | None = None,
) -> DemoRun:
    world = MappingWorld(with_dog(home, place), home.claude_start)
    steps: list[StepRecord] = []

    def keep(message: Message) -> None:
        if message["role"] == "assistant":
            steps.append(step_of(message, len(world.trail) - 1))
        if on_message is not None:
            on_message(message)

    result = explore(world, DOG_KIND, model, notes=HomeNotes(), limits=limits, on_message=keep)
    if result.stop is Stop.ERROR:
        msg = f"The search for {place.id!r} ended with an error: {result.error}"
        raise RuntimeError(msg)
    found = result.found is not None and result.found.position == place.position
    found_at = len(world.trail) - 1 if found else None
    if found:
        world.go_to(Pose2D(place.position.x, place.position.y), timeout_s=DRIVE_TIMEOUT_S)
        if world.trail[-1].distance_to(place.position) > AT_THE_DOG_M:
            msg = f"The car did not get to the dog at {place.id!r}."
            raise RuntimeError(msg)
    cells_in_a_row = round(home.size[0] / world.grid.cell_size)
    return DemoRun(
        id=place.id,
        label=place.label,
        model=model_id,
        dog=(place.position.x, place.position.y),
        outcome=result.stop.value,
        found_at=found_at,
        model_calls=result.model_calls,
        cost_usd=round(price.cost_usd(result), 4),
        trail=[(point.x, point.y) for point in world.trail],
        looks=list(world.look_steps),
        steps=[step for step in steps if step["say"] or step["calls"]],
        scans=[
            ScanRecord(
                trail_index=scan.trail_index,
                cells=[row * cells_in_a_row + column for column, row in scan.cells],
            )
            for scan in world.scans
        ],
    )
