import threading
from functools import cache
from pathlib import Path
from typing import cast

import pytest
from car_agent import (
    SYSTEM_PROMPT,
    PlaceNames,
    ScriptedModel,
    SearchResult,
    Stop,
    ToolCall,
    Turn,
    bedrock_model,
    search,
)
from car_core import Car, Detection, House, NavResult, NavStatus, Point2D, Pose2D
from car_sim import HouseWorld, read_houses
from strands.models import BedrockModel
from strands.types.content import Message, Messages
from strands.types.event_loop import Usage
from strands.types.tools import ToolResult

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
MAP_KINDS = frozenset({"Bed", "CounterTop", "DiningTable", "Dresser"})
START = Point2D(9.375, 6.625)
COUNTER_STOP = Pose2D(6.375, 10.125)
LOOK = ToolCall("look_around", {})
GIVE_UP = ToolCall("give_up", {"reason": "It is not here."})
WAIT_FOR_A_LOOK_S = 0.2
NEAREST_FROM_THE_START = (
    "Nearest furniture that no look has returned yet: Bed_1 0.1 m, Dresser_1 1.4 m, "
    "Dresser_3 2.6 m, DiningTable_1 3.5 m, Dresser_2 4.0 m, Bed_3 4.4 m, CounterTop_1 4.5 m, "
    "DiningTable_2 6.5 m."
)


def go_to(place: str) -> ToolCall:
    return ToolCall("go_to", {"place": place})


def report_found(name: str) -> ToolCall:
    return ToolCall("report_found", {"name": name})


@cache
def full_house() -> House:
    return list(read_houses(SAMPLE_FILE))[2]


def known_map() -> House:
    house = full_house()
    furniture = tuple(
        item for item in house.items if item.holder_id is None and item.kind in MAP_KINDS
    )
    return House(house.rooms, house.openings, furniture)


def coffee_machine() -> Detection:
    return next(
        Detection(item.kind, item.position)
        for item in full_house().items
        if item.kind == "CoffeeMachine"
    )


def run(
    script: list[Turn], car: Car | None = None, *, turns: int = 60, tokens: int = 400_000
) -> tuple[SearchResult, ScriptedModel]:
    model = ScriptedModel(script)
    world = car or HouseWorld(full_house(), START)
    result = search(
        world, known_map(), "CoffeeMachine", model, limits={"turns": turns, "total_tokens": tokens}
    )
    return result, model


def tool_results(transcript: Messages) -> list[ToolResult]:
    return [
        block["toolResult"]
        for message in transcript
        for block in message["content"]
        if "toolResult" in block
    ]


def result_texts(transcript: Messages) -> list[tuple[str, str]]:
    return [
        (result.get("status", ""), result["content"][0].get("text", ""))
        for result in tool_results(transcript)
    ]


class StuckCar:
    def __init__(self, status: NavStatus, detections: tuple[Detection, ...]) -> None:
        self.status = status
        self.detections = detections

    def pose(self) -> Pose2D:
        return Pose2D(START.x, START.y)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        del goal
        return NavResult(self.status, self.pose(), timeout_s)

    def look_around(self) -> tuple[Detection, ...]:
        return self.detections


class OrderCar:
    def __init__(self) -> None:
        self.events: list[str] = []
        self._look_started = threading.Event()

    def pose(self) -> Pose2D:
        return Pose2D(START.x, START.y)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        del timeout_s
        self._look_started.wait(WAIT_FOR_A_LOOK_S)
        self.events.append("drive")
        return NavResult(NavStatus.ARRIVED, goal, 1.0)

    def look_around(self) -> tuple[Detection, ...]:
        self._look_started.set()
        self.events.append("look")
        return ()


def test_a_search_drives_looks_and_reports_the_target() -> None:
    result, model = run([[go_to("CounterTop_1")], [LOOK], [report_found("coffeemachine_1 ")]])

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert result.error is None
    assert result.model_calls == len(model.requests) == 3
    assert (result.input_tokens, result.output_tokens) == (3000, 300)
    assert (result.cache_read_tokens, result.cache_write_tokens) == (0, 0)
    assert result.model_latency_s == pytest.approx(0.003)
    assert result_texts(result.transcript)[-1] == ("success", "Recorded. The search has ended.")
    last = result.transcript[-1]
    assert last["role"] == "assistant"
    assert last["content"] == [{"text": "The harness ended the search after an end tool."}]


def test_the_model_gets_the_system_prompt_the_first_message_and_the_four_tools() -> None:
    _, model = run(["I stop."])

    request = model.requests[0]
    assert request.system_prompt == SYSTEM_PROMPT
    assert request.messages[0]["content"][0].get("text") == (
        "Find: CoffeeMachine\n"
        "\n"
        "The car is at (9.38, 6.62) in Bedroom_1.\n"
        "\n"
        "Rooms and furniture, with positions in metres (x, y):\n"
        "Kitchen_1\n"
        "  DiningTable_1 (5.85, 6.75)\n"
        "  CounterTop_1 (6.37, 10.03)\n"
        "LivingRoom_1\n"
        "  DiningTable_2 (3.00, 5.23)\n"
        "LivingRoom_2\n"
        "  DiningTable_3 (3.88, 2.66)\n"
        "Bathroom_1\n"
        "  (no furniture)\n"
        "Bedroom_1\n"
        "  Bed_1 (9.43, 6.52)\n"
        "  Dresser_1 (8.76, 7.94)\n"
        "Bedroom_2\n"
        "  Bed_2 (16.29, 5.48)\n"
        "  Dresser_2 (13.11, 5.14)\n"
        "Bedroom_3\n"
        "  Bed_3 (11.74, 2.88)\n"
        "  Dresser_3 (9.18, 4.02)\n"
        "\n"
        "Doors:\n"
        "Bathroom_1 - LivingRoom_2\n"
        "LivingRoom_1 - LivingRoom_2\n"
        "Bedroom_1 - Bedroom_2\n"
        "Bedroom_3 - Bedroom_1\n"
        "Kitchen_1 - Bedroom_1\n"
        "Kitchen_1 - LivingRoom_1"
    )
    specs = {spec["name"]: spec for spec in request.tool_specs}
    assert list(specs) == ["go_to", "look_around", "report_found", "give_up"]
    properties = cast(
        "dict[str, dict[str, str]]", specs["go_to"]["inputSchema"]["json"]["properties"]
    )
    assert properties["place"]["description"].startswith(
        "The name of a place, exactly as the first message"
    )


def test_on_message_gets_each_message_of_the_transcript_while_the_search_runs() -> None:
    world = HouseWorld(full_house(), START)
    seen: list[tuple[str, int]] = []
    delivered: Messages = []

    def collect(message: Message) -> None:
        delivered.append(message)
        seen.append((message["role"], len(world.look_steps)))

    result = search(
        world,
        known_map(),
        "CoffeeMachine",
        ScriptedModel([[go_to("CounterTop_1")], [LOOK], [report_found("CoffeeMachine_1")]]),
        on_message=collect,
    )

    assert delivered == result.transcript
    assert seen == [
        ("user", 0),
        ("assistant", 0),
        ("user", 0),
        ("assistant", 0),
        ("user", 1),
        ("assistant", 1),
        ("user", 1),
        ("assistant", 1),
    ]


def test_a_look_names_known_furniture_with_its_map_name() -> None:
    result, _ = run([[go_to("CounterTop_1")], [LOOK], "I stop."])

    drive, look = result_texts(result.transcript)
    assert drive == (
        "success",
        "Arrived at CounterTop_1. The car is at (6.38, 10.12) in Kitchen_1. The drive took 17 s.",
    )
    assert look[1].startswith("The car sees 17 things: CounterTop_1, SoapBottle_1, Pencil_1,")
    assert "CoffeeMachine_1" in look[1]


def test_the_tool_calls_of_one_turn_run_one_after_the_other() -> None:
    car = OrderCar()

    run([[go_to("Bed_1"), LOOK], "I stop."], car)

    assert car.events == ["drive", "look"]


@pytest.mark.parametrize(
    "late_call", [go_to("Bed_1"), LOOK, GIVE_UP], ids=["go_to", "look_around", "give_up"]
)
def test_a_tool_call_after_the_report_is_refused_and_the_report_stays(late_call: ToolCall) -> None:
    world = HouseWorld(full_house(), START)
    turns: list[Turn] = [
        [go_to("CounterTop_1")],
        [LOOK],
        [report_found("CoffeeMachine_1"), late_call],
    ]

    result, model = run(turns, world)

    assert result.stop is Stop.FOUND
    assert result.found == coffee_machine()
    assert len(model.requests) == 3
    assert result_texts(result.transcript)[-1] == ("error", "Error: The search has ended.")
    assert world.pose() == COUNTER_STOP
    assert len(world.look_steps) == 1


def test_a_report_of_a_thing_that_no_look_returned_is_refused() -> None:
    result, _ = run([[report_found("Dresser_1")], [report_found("CoffeeMachine_1")], "I stop."])

    refusals = result_texts(result.transcript)
    assert refusals == [
        ("error", "Error: No look returned 'Dresser_1'. Report only a thing that a look returned."),
        (
            "error",
            "Error: No look returned 'CoffeeMachine_1'. Report only a thing that a look returned.",
        ),
    ]
    assert result.found is None
    assert result.stop is Stop.NO_REPORT


def test_a_report_of_another_kind_at_a_position_that_a_look_returned_is_refused() -> None:
    bed = next(item for item in known_map().items if item.kind == "Bed")
    car = StuckCar(NavStatus.ARRIVED, (Detection("CoffeeMachine", bed.position),))

    result, _ = run([[LOOK], [report_found("Bed_1")], "I stop."], car)

    assert result_texts(result.transcript)[1] == (
        "error",
        "Error: No look returned 'Bed_1'. Report only a thing that a look returned.",
    )
    assert result.found is None
    assert result.stop is Stop.NO_REPORT


def test_an_unknown_place_lists_the_known_places_and_the_car_stays() -> None:
    world = HouseWorld(full_house(), START)

    result, _ = run([[go_to("Garage")], "I stop."], world)

    status, text = result_texts(result.transcript)[0]
    assert status == "error"
    assert text.startswith("Error: No place has the name 'Garage'. Known places: DiningTable_1,")
    assert text.endswith("Bed_3, Dresser_3.")
    assert world.distance_driven == 0.0


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (NavStatus.BLOCKED, "The car cannot reach Bed_1: no free path goes there."),
        (NavStatus.TIMED_OUT, "The car did not reach Bed_1 in time and stopped on the way."),
    ],
)
def test_a_drive_that_fails_says_so_and_says_where_the_car_is(status: NavStatus, text: str) -> None:
    result, _ = run([[go_to("Bed_1"), LOOK], "I stop."], StuckCar(status, ()))

    drive, look = result_texts(result.transcript)
    assert drive == (
        "success",
        f"{text} The car is at (9.38, 6.62) in Bedroom_1. The drive took 600 s.",
    )
    assert look == ("success", f"The car sees nothing here. {NEAREST_FROM_THE_START}")


def test_a_look_counts_one_thing_in_the_singular() -> None:
    car = StuckCar(NavStatus.ARRIVED, (Detection("Mug", Point2D(1.0, 1.0)),))

    result, _ = run([[LOOK], [report_found("Mug_1")]], car)

    assert result_texts(result.transcript)[0] == (
        "success",
        f"The car sees 1 thing: Mug_1. {NEAREST_FROM_THE_START}",
    )
    assert result.found == Detection("Mug", Point2D(1.0, 1.0))


def test_a_look_lists_the_eight_nearest_pieces_of_furniture_with_distances() -> None:
    result, _ = run([[LOOK], "I stop."], StuckCar(NavStatus.ARRIVED, ()))

    assert result_texts(result.transcript) == [
        ("success", f"The car sees nothing here. {NEAREST_FROM_THE_START}")
    ]


def test_a_look_does_not_list_furniture_that_a_look_returned() -> None:
    result, _ = run([[LOOK], [go_to("CounterTop_1")], [LOOK], "I stop."])

    first_look, _, second_look = (text for _, text in result_texts(result.transcript))
    assert first_look.startswith("The car sees 6 things: Bed_1, Pillow_1,")
    assert first_look.endswith(
        "Nearest furniture that no look has returned yet: Dresser_3 2.6 m, DiningTable_1 3.5 m, "
        "Dresser_2 4.0 m, Bed_3 4.4 m, CounterTop_1 4.5 m, DiningTable_2 6.5 m, "
        "DiningTable_3 6.8 m, Bed_2 7.0 m."
    )
    assert second_look.startswith("The car sees 17 things: CounterTop_1, SoapBottle_1,")
    assert second_look.endswith(
        "Nearest furniture that no look has returned yet: DiningTable_1 3.4 m, "
        "DiningTable_2 5.9 m, Dresser_3 6.7 m, DiningTable_3 7.9 m, Dresser_2 8.4 m, "
        "Bed_3 9.0 m, Bed_2 11.0 m."
    )


def test_a_look_says_so_when_a_look_returned_each_piece_of_furniture() -> None:
    furniture = tuple(Detection(item.kind, item.position) for item in known_map().items)

    result, _ = run([[LOOK], "I stop."], StuckCar(NavStatus.ARRIVED, furniture))

    assert result_texts(result.transcript) == [
        (
            "success",
            (
                "The car sees 10 things: DiningTable_1, CounterTop_1, DiningTable_2, "
                "DiningTable_3, Bed_1, Dresser_1, Bed_2, Dresser_2, Bed_3, Dresser_3. "
                "Each piece of furniture has been returned by a look."
            ),
        )
    ]


def test_give_up_ends_the_search_with_no_position() -> None:
    result, model = run([[GIVE_UP]])

    assert result.found is None
    assert result.stop is Stop.GAVE_UP
    assert len(model.requests) == 1


def test_a_turn_that_ends_with_no_end_tool_is_no_report() -> None:
    result, _ = run(["The coffee machine is probably in the kitchen."])

    assert result.found is None
    assert result.stop is Stop.NO_REPORT


def test_the_turn_limit_stops_the_search_and_the_transcript_keeps_every_message() -> None:
    result, model = run([[LOOK]] * 30, turns=25)

    assert result.stop is Stop.TURN_LIMIT
    assert result.model_calls == len(model.requests) == 25
    assert len(result.transcript) == 1 + 2 * 25


def test_the_token_limit_stops_the_search() -> None:
    result, model = run([[LOOK]] * 10, tokens=2500)

    assert result.stop is Stop.TOKEN_LIMIT
    assert len(model.requests) == 3


def test_a_model_error_ends_the_search_and_keeps_what_the_search_used() -> None:
    world = HouseWorld(full_house(), START)

    result, _ = run([[go_to("CounterTop_1")], [LOOK]], world)

    assert result.stop is Stop.ERROR
    assert result.error == "The script has no turn left for model call 3."
    assert result.found is None
    assert result.model_calls == 3
    assert (result.input_tokens, result.output_tokens) == (2000, 200)
    assert len(result.transcript) == 5
    assert len(world.look_steps) == 1


def test_an_error_in_the_first_model_call_ends_the_search_with_the_error() -> None:
    result, _ = run([])

    assert result.stop is Stop.ERROR
    assert result.error == "The script has no turn left for model call 1."
    assert result.model_calls == 1
    assert (result.input_tokens, result.output_tokens) == (0, 0)
    assert len(result.transcript) == 1


@pytest.mark.parametrize(
    "usage",
    [
        {
            "inputTokens": 100,
            "outputTokens": 10,
            "totalTokens": 610,
            "cacheReadInputTokens": 400,
            "cacheWriteInputTokens": 100,
        },
        {
            "inputTokens": 600,
            "outputTokens": 10,
            "totalTokens": 610,
            "cacheReadInputTokens": 400,
            "cacheWriteInputTokens": 100,
        },
    ],
)
def test_input_tokens_count_cached_tokens_one_time(usage: Usage) -> None:
    model = ScriptedModel(["I stop."], usage)

    result = search(HouseWorld(full_house(), START), known_map(), "Mug", model)

    assert result.input_tokens == 600
    assert (result.cache_read_tokens, result.cache_write_tokens) == (400, 100)


def test_place_names_count_each_kind_and_give_the_same_name_again() -> None:
    names = PlaceNames()

    assert names.name("Sofa", Point2D(1.0, 2.0)) == "Sofa_1"
    assert names.name("Mug", Point2D(1.0, 2.0)) == "Mug_1"
    assert names.name("Sofa", Point2D(3.0, 4.0)) == "Sofa_2"
    assert names.name("Sofa", Point2D(1.0, 2.0)) == "Sofa_1"
    assert names.names() == ("Sofa_1", "Mug_1", "Sofa_2")
    assert names.thing(" sofa_2 ") == Detection("Sofa", Point2D(3.0, 4.0))
    assert names.thing("Mug_1") == Detection("Mug", Point2D(1.0, 2.0))
    assert names.thing("Sofa_3") is None


def test_the_bedrock_model_uses_the_model_id_and_automatic_caching(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "not-a-real-key")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")

    model = bedrock_model("global.anthropic.claude-haiku-5-5")

    assert isinstance(model, BedrockModel)
    assert model.config.get("model_id") == "global.anthropic.claude-haiku-5-5"
    cache_config = model.config.get("cache_config")
    assert cache_config is not None
    assert cache_config.strategy == "auto"
