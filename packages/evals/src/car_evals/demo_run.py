"""One run of the race demo (decision 0047): the explore agent searches the demo home for the dog,
and `record_search` keeps what the app needs to play that search again.

- `model`: the id of the model that searched.
- `home`: the fingerprint of the home that it searched.
- `trail`: each cell centre that the car stood on, in metres.
- `steps`: each message of the model, with `got`, the text that it read just before (the first
  message or the results of its tools), its words, its tool calls, and the `trail_index` where the
  car stood when the message came.
- `looks`: the `trail_index` of each look.
- `scans`: the cells that each lidar scan added to the map. A cell is one number: its row times
  the cells in one row of the home, plus its column.
- `found_at`: the `trail_index` of the report, or null when the search ended without the dog. The
  trail after it is not a choice of the model: code sends the car to the dog that it reported.

The agent searches the home with y growing up (`demo_home.mirrored`), and the record turns each
position back to the map of the app. The positions in `got` stay as the model read them. The model
also gets the demo prompt, so that its words make sense to a visitor, and a higher token limit than
the evals: with their 400,000 tokens, one of the first six searches ended after it saw the dog and
before the second look.
"""

from collections.abc import Callable
from typing import Any, TypedDict

from car_agent import HomeNotes, Stop, explore
from car_agent.search import HARNESS_END, MAX_TURNS
from car_core import Metres, Point2D, Pose2D
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_evals.cost import Price
from car_evals.demo_home import (
    DemoHome,
    DemoWorld,
    HidingPlace,
    mirrored,
    mirrored_point,
    with_dog,
)
from car_evals.dog import DOG_KIND

DRIVE_TIMEOUT_S = 600.0
AT_THE_DOG_M: Metres = 1.0
DEMO_TOTAL_TOKENS = 600_000
DEMO_LIMITS: Limits = {"turns": MAX_TURNS, "total_tokens": DEMO_TOTAL_TOKENS}


class CallRecord(TypedDict):
    tool: str
    input: dict[str, Any]


class StepRecord(TypedDict):
    trail_index: int
    got: str
    say: str
    calls: list[CallRecord]


class ScanRecord(TypedDict):
    trail_index: int
    cells: list[int]


class DemoRun(TypedDict):
    id: str
    label: str
    model: str
    home: str
    dog: tuple[Metres, Metres]
    outcome: str
    found_at: int | None
    model_calls: int
    cost_usd: float
    trail: list[tuple[Metres, Metres]]
    looks: list[int]
    steps: list[StepRecord]
    scans: list[ScanRecord]


def text_of(message: Message) -> str:
    return "\n".join(
        part["text"]
        for block in message["content"]
        for part in (block["toolResult"]["content"] if "toolResult" in block else [block])
        if "text" in part
    )


def step_of(message: Message, got: str, trail_index: int) -> StepRecord:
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
    return StepRecord(trail_index=trail_index, got=got, say="\n".join(said), calls=calls)


def record_search(  # noqa: PLR0913
    home: DemoHome,
    place: HidingPlace,
    model: Model,
    model_id: str,
    price: Price,
    *,
    limits: Limits = DEMO_LIMITS,
    on_message: Callable[[Message], None] | None = None,
) -> DemoRun:
    dog = mirrored_point(home, place.position)
    world = DemoWorld(
        mirrored(home, with_dog(home, place)), mirrored_point(home, home.claude_start)
    )
    steps: list[StepRecord] = []
    got = ""

    def keep(message: Message) -> None:
        nonlocal got
        if message["role"] == "assistant":
            steps.append(step_of(message, got, len(world.trail) - 1))
        else:
            got = text_of(message)
        if on_message is not None:
            on_message(message)

    result = explore(
        world,
        DOG_KIND,
        model,
        notes=HomeNotes(),
        limits=limits,
        on_message=keep,
        demo=True,
    )
    if result.stop is Stop.ERROR:
        msg = f"The search for {place.id!r} ended with an error: {result.error}"
        raise RuntimeError(msg)
    found = result.found is not None and result.found.position == dog
    found_at = len(world.trail) - 1 if found else None
    if found:
        world.go_to(Pose2D(dog.x, dog.y), timeout_s=DRIVE_TIMEOUT_S)
        if world.trail[-1].distance_to(dog) > AT_THE_DOG_M:
            msg = f"The car did not get to the dog at {place.id!r}."
            raise RuntimeError(msg)
    columns, rows = (round(side / world.grid.cell_size) for side in home.size)

    def on_the_map(point: Point2D) -> tuple[Metres, Metres]:
        back = mirrored_point(home, point)
        return back.x, back.y

    return DemoRun(
        id=place.id,
        label=place.label,
        model=model_id,
        home=home.fingerprint,
        dog=(place.position.x, place.position.y),
        outcome=result.stop.value,
        found_at=found_at,
        model_calls=result.model_calls,
        cost_usd=round(price.cost_usd(result), 4),
        trail=[on_the_map(point) for point in world.trail],
        looks=list(world.look_steps),
        steps=[step for step in steps if step["say"] or step["calls"]],
        scans=[
            ScanRecord(
                trail_index=scan.trail_index,
                cells=[(rows - 1 - row) * columns + column for column, row in scan.cells],
            )
            for scan in world.scans
        ],
    )
