import threading
from collections import Counter
from dataclasses import replace
from functools import cache
from pathlib import Path
from typing import cast

import pytest
from car_agent import (
    RATING_PROMPT,
    SYSTEM_PROMPT,
    PlaceNames,
    ScriptedModel,
    SearchResult,
    Stop,
    ToolCall,
    Turn,
    bedrock_model,
    next_place,
    rated_search,
    search,
)
from car_core import (
    FURNITURE_KINDS,
    Car,
    Detection,
    House,
    NavResult,
    NavStatus,
    Point2D,
    Pose2D,
    Sighting,
)
from car_sim import Fault, Faults, HouseWorld, read_houses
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


def rooms_map() -> House:
    house = full_house()
    return House(house.rooms, house.openings, ())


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
    result, model = run(
        [[go_to("CounterTop_1")], [LOOK], [LOOK], [report_found("coffeemachine_1 ")]]
    )

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert result.error is None
    assert result.model_calls == len(model.requests) == 4
    assert (result.input_tokens, result.output_tokens) == (4000, 400)
    assert (result.cache_read_tokens, result.cache_write_tokens) == (0, 0)
    assert result.model_latency_s == pytest.approx(0.004)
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
        "The name of a room or a place, exactly as the first message"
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
        ScriptedModel([[go_to("CounterTop_1")], [LOOK], [LOOK], [report_found("CoffeeMachine_1")]]),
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
        ("user", 2),
        ("assistant", 2),
        ("user", 2),
        ("assistant", 2),
    ]


def test_a_look_names_known_furniture_with_its_map_name() -> None:
    result, _ = run([[go_to("CounterTop_1")], [LOOK], "I stop."])

    drive, look = result_texts(result.transcript)
    assert drive == (
        "success",
        "Arrived at CounterTop_1. The car is at (6.38, 10.12) in Kitchen_1. The drive took 17 s.",
    )
    assert look[1].startswith(
        "The car sees 26 things: DiningTable_1, Chair_1, Chair_2, Chair_3, Chair_4, CounterTop_1,"
    )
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
        [LOOK],
        [report_found("CoffeeMachine_1"), late_call],
    ]

    result, model = run(turns, world)

    assert result.stop is Stop.FOUND
    assert result.found == coffee_machine()
    assert len(model.requests) == 4
    assert result_texts(result.transcript)[-1] == ("error", "Error: The search has ended.")
    assert world.pose() == COUNTER_STOP
    assert len(world.look_steps) == 2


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


def test_a_report_of_a_thing_that_one_look_returned_is_refused_and_a_second_look_confirms_it() -> (
    None
):
    world = HouseWorld(full_house(), START)
    script: list[Turn] = [
        [go_to("CounterTop_1")],
        [LOOK],
        [report_found("CoffeeMachine_1")],
        [LOOK],
        [report_found("CoffeeMachine_1")],
    ]

    result, _ = run(script, world)

    refusal = result_texts(result.transcript)[2]
    assert refusal == (
        "error",
        (
            "Error: Only one look returned CoffeeMachine_1. A look can show a thing that is not "
            "there. Look again, and report it only when a second look also returns it."
        ),
    )
    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert len(world.look_steps) == 2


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
    assert text.startswith(
        "Error: No place has the name 'Garage'. Known places: Kitchen_1, LivingRoom_1, "
        "LivingRoom_2, Bathroom_1, Bedroom_1, Bedroom_2, Bedroom_3, DiningTable_1,"
    )
    assert text.endswith("Bed_3, Dresser_3.")
    assert world.distance_driven == 0.0


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (
            NavStatus.BLOCKED,
            (
                "The car could not reach Bed_1. Something blocks the way, and it can be gone on a "
                "second try."
            ),
        ),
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
    assert look == ("success", "The car sees nothing here.")


def test_with_rooms_only_the_first_message_says_that_the_furniture_is_not_known() -> None:
    model = ScriptedModel(["I stop."])

    search(HouseWorld(full_house(), START), rooms_map(), "CoffeeMachine", model)

    text = model.requests[0].messages[0]["content"][0].get("text", "")
    assert model.requests[0].system_prompt == SYSTEM_PROMPT
    assert "\nKitchen_1\n  (furniture not known)\nLivingRoom_1\n  (furniture not known)\n" in text
    assert text.count("(furniture not known)") == len(full_house().rooms)
    assert text.endswith("\nKitchen_1 - Bedroom_1\nKitchen_1 - LivingRoom_1")


def test_with_rooms_only_the_car_drives_into_a_room_and_then_to_furniture_that_a_look_named() -> (
    None
):
    world = HouseWorld(full_house(), START)
    script: list[Turn] = [
        [go_to("Kitchen_1")],
        [LOOK],
        [go_to("CounterTop_1")],
        [LOOK],
        [LOOK],
        [report_found("CoffeeMachine_1")],
    ]

    result = search(world, rooms_map(), "CoffeeMachine", ScriptedModel(script))

    drive, room_look, *_ = result_texts(result.transcript)
    kitchen = full_house().rooms[0]
    assert drive == (
        "success",
        "Arrived at Kitchen_1. The car is at (6.38, 7.38) in Kitchen_1. The drive took 17 s.",
    )
    assert world.trail[world.look_steps[0]].distance_to(kitchen.inside_point()) < 0.25
    assert "CounterTop_1" in room_look[1]
    assert "CoffeeMachine_1" not in room_look[1]
    assert result.found == coffee_machine()
    assert world.pose() == COUNTER_STOP


def test_a_look_counts_one_thing_in_the_singular() -> None:
    car = StuckCar(NavStatus.ARRIVED, (Detection("Mug", Point2D(1.0, 1.0)),))

    result, _ = run([[LOOK], [LOOK], [report_found("Mug_1")]], car)

    assert result_texts(result.transcript)[0] == ("success", "The car sees 1 thing: Mug_1.")
    assert result.found == Detection("Mug", Point2D(1.0, 1.0))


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


def give_ratings(ratings: dict[str, int]) -> ToolCall:
    return ToolCall("give_ratings", {"ratings": ratings})


def rate(script: list[Turn], car: Car | None = None) -> tuple[SearchResult, ScriptedModel]:
    model = ScriptedModel(script)
    world = car or HouseWorld(full_house(), START)
    return rated_search(world, known_map(), "CoffeeMachine", model), model


def test_the_planner_divides_the_rating_by_the_distance() -> None:
    places = {"Dresser_1": Point2D(8.0, 0.0), "Bed_1": Point2D(1.8, 0.0)}
    here = Point2D(0.0, 0.0)

    likely_and_far = next_place(places, {"Dresser_1": 6, "Bed_1": 1}, here, floor=0.0, k_m=0.0)
    less_likely = next_place(places, {"Dresser_1": 2, "Bed_1": 1}, here, floor=0.0, k_m=0.0)

    assert likely_and_far == "Dresser_1"
    assert less_likely == "Bed_1"


def test_the_floor_gives_an_unrated_near_piece_a_chance() -> None:
    places = {"Dresser_1": Point2D(3.0, 0.0), "Bed_1": Point2D(1.0, 0.0)}
    ratings = {"Dresser_1": 1}
    here = Point2D(0.0, 0.0)

    assert next_place(places, ratings, here, floor=0.0, k_m=0.0) == "Dresser_1"
    assert next_place(places, ratings, here, floor=1.0, k_m=0.0) == "Bed_1"


def test_k_makes_a_very_near_piece_count_less() -> None:
    places = {"Dresser_1": Point2D(3.0, 0.0), "Bed_1": Point2D(0.5, 0.0)}
    ratings = {"Dresser_1": 3, "Bed_1": 1}
    here = Point2D(0.0, 0.0)

    assert next_place(places, ratings, here, floor=0.0, k_m=0.0) == "Bed_1"
    assert next_place(places, ratings, here, floor=0.0, k_m=1.0) == "Dresser_1"


def test_a_tie_in_the_planner_goes_to_the_nearer_piece() -> None:
    places = {"Dresser_1": Point2D(2.0, 0.0), "Bed_1": Point2D(1.0, 0.0)}

    chosen = next_place(places, {"Dresser_1": 4, "Bed_1": 2}, Point2D(0.0, 0.0), floor=0.0, k_m=0.0)

    assert chosen == "Bed_1"


def test_the_planner_has_no_place_when_no_furniture_is_unchecked() -> None:
    assert next_place({}, {"Bed_1": 5}, Point2D(0.0, 0.0)) is None


def test_a_rated_search_looks_drives_to_the_best_unchecked_piece_and_finds_the_target() -> None:
    world = HouseWorld(full_house(), START)

    result, model = rate([[give_ratings({"Bed_1": 10, "CounterTop_1": 9})]], world)

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert result.error is None
    assert result.model_calls == len(model.requests) == 1
    assert world.pose() == COUNTER_STOP
    assert len(world.look_steps) == 3
    request = model.requests[0]
    assert request.system_prompt == RATING_PROMPT
    assert request.messages[0]["content"][0].get("text", "").startswith("Find: CoffeeMachine\n")
    assert [spec["name"] for spec in request.tool_specs] == ["give_ratings"]
    assert result.transcript[-1]["content"] == [
        {"text": "The harness ended the search after an end tool."}
    ]


def test_an_unknown_name_and_a_rating_above_10_are_tool_errors_that_the_model_can_correct() -> None:
    world = HouseWorld(full_house(), START)
    script: list[Turn] = [
        [give_ratings({"Garage": 5})],
        [give_ratings({"CounterTop_1": 11})],
        [give_ratings({" countertop_1 ": 9})],
    ]

    result, model = rate(script, world)

    (unknown_status, unknown), too_high, recorded = result_texts(result.transcript)
    assert unknown_status == "error"
    assert unknown.startswith("Error: Nothing to rate has the name 'Garage'. Names to rate: ")
    assert too_high == (
        "error",
        "Error: The rating of CounterTop_1 must be a whole number from 0 to 10, got 11.",
    )
    assert recorded == (
        "success",
        "Recorded. The car now searches by the ratings and the distances.",
    )
    assert len(model.requests) == 3
    assert result.stop is Stop.FOUND
    assert world.pose() == COUNTER_STOP


@pytest.mark.parametrize(
    ("status", "tries"),
    [(NavStatus.ARRIVED, 1), (NavStatus.BLOCKED, 2), (NavStatus.TIMED_OUT, 2)],
)
def test_a_rated_search_drives_to_each_piece_in_two_rounds_and_then_gives_up(
    status: NavStatus, tries: int
) -> None:
    car = CountingCar(status)

    result, _ = rate([[give_ratings({})]], car)

    assert result.found is None
    assert result.stop is Stop.GAVE_UP
    assert len(set(car.goals)) == len(known_map().items) == 10
    assert set(Counter(car.goals).values()) == {2 * tries}
    assert car.looks == 21


def test_after_a_missed_look_the_second_round_looks_again_and_finds_the_target() -> None:
    car = CountingCar(NavStatus.ARRIVED, looks=[()] * 11 + [(coffee_machine(),)] * 2)

    result, _ = rate([[give_ratings({})]], car)

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert len(car.goals) == 11


def test_a_rated_search_drives_again_after_a_blocked_drive_and_finds_the_target() -> None:
    faults = Faults("CoffeeMachine", "seed", p_block=1.0, p_timeout=0.0, p_miss=0.0, p_phantom=0.0)
    world = GoalRecorder(full_house(), START, faults)

    result, _ = rate([[give_ratings({"Bed_1": 10, "CounterTop_1": 9})]], world)

    assert result.found == coffee_machine()
    assert world.pose() == COUNTER_STOP
    assert world.faults_met[Fault.BLOCKED] == 1
    counter_top = next(item for item in known_map().items if item.kind == "CounterTop")
    assert world.goals == [counter_top.position] * 2


PHANTOM = Detection("CoffeeMachine", Point2D(16.29, 5.48))


@pytest.mark.parametrize(
    ("looks", "drives"),
    [
        pytest.param([(coffee_machine(),), (coffee_machine(),)], 0, id="two looks"),
        pytest.param([(coffee_machine(),), (), (coffee_machine(),)], 0, id="a miss in the second"),
        pytest.param(
            [(PHANTOM,), (), (), (coffee_machine(),), (coffee_machine(),)], 1, id="phantom"
        ),
    ],
)
def test_a_rated_search_reports_a_target_that_two_of_three_looks_from_one_place_returned(
    looks: list[tuple[Detection, ...]], drives: int
) -> None:
    car = CountingCar(NavStatus.ARRIVED, looks=looks)

    result, _ = rate([[give_ratings({})]], car)

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert car.looks == len(looks)
    assert len(car.goals) == drives


@pytest.mark.parametrize("shift", [0.5 * step for step in range(1, 9)])
def test_a_tie_between_two_targets_goes_to_the_one_that_the_first_look_returned_first(
    shift: float,
) -> None:
    first = Detection("CoffeeMachine", Point2D(START.x + shift, START.y))
    second = Detection("CoffeeMachine", Point2D(START.x, START.y + shift))
    car = CountingCar(NavStatus.ARRIVED, looks=[(first, second), (second, first)])

    result, _ = rate([[give_ratings({})]], car)

    assert result.found == first


def test_the_first_round_skips_a_piece_that_a_look_returned_up_close_and_the_second_does_not() -> (
    None
):
    furniture = tuple(Detection(item.kind, item.position) for item in known_map().items)
    car = CountingCar(NavStatus.ARRIVED, furniture)

    result, _ = rate([[give_ratings({})]], car)

    near = {thing.position for thing in furniture if thing.position.distance_to(START) <= 1.5}
    driven = [Point2D(goal.x, goal.y) for goal in car.goals]
    everything = {thing.position for thing in furniture}
    assert result.stop is Stop.GAVE_UP
    assert len(near) == 2
    assert len(driven) == 8 + 10
    assert set(driven[:8]) == everything - near
    assert set(driven[8:]) == everything


class DrivingCar:
    def __init__(
        self, furniture: tuple[Detection, ...], target: Detection, holder: Point2D
    ) -> None:
        self.furniture = furniture
        self.target = target
        self.holder = holder
        self.here = Pose2D(START.x, START.y)
        self.goals: list[Point2D] = []

    def pose(self) -> Pose2D:
        return self.here

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        self.goals.append(Point2D(goal.x, goal.y))
        self.here = goal
        return NavResult(NavStatus.ARRIVED, goal, timeout_s)

    def look_around(self) -> tuple[Detection, ...]:
        at_holder = Point2D(self.here.x, self.here.y) == self.holder
        return (*self.furniture, self.target) if at_holder else self.furniture


def test_the_second_round_drives_to_a_near_piece_that_holds_the_target_out_of_sight() -> None:
    furniture = tuple(Detection(item.kind, item.position) for item in known_map().items)
    holder = next(thing.position for thing in furniture if thing.position.distance_to(START) <= 1.5)
    target = Detection("CoffeeMachine", Point2D(holder.x + 0.3, holder.y))
    car = DrivingCar(furniture, target, holder)

    result, _ = rate([[give_ratings({})]], car)

    assert result.found == target
    assert result.stop is Stop.FOUND
    assert holder not in car.goals[:8]
    assert car.goals[-1] == holder


@pytest.mark.parametrize(
    ("script", "stop"), [([], Stop.ERROR), (["I rate nothing."], Stop.NO_REPORT)]
)
def test_a_rating_call_with_no_ratings_ends_the_search_before_any_drive(
    script: list[Turn], stop: Stop
) -> None:
    world = HouseWorld(full_house(), START)

    result, _ = rate(script, world)

    assert result.stop is stop
    assert result.found is None
    assert world.distance_driven == 0.0
    assert world.look_steps == []


def test_with_rooms_only_a_rated_search_rates_the_rooms_and_searches_the_best_room_first() -> None:
    world = HouseWorld(full_house(), START)
    model = ScriptedModel([[give_ratings({"Kitchen_1": 10})]])

    result = rated_search(world, rooms_map(), "CoffeeMachine", model)

    looked_from = [world.trail[step] for step in world.look_steps]
    kitchen = full_house().rooms[0]
    assert model.requests[0].system_prompt == RATING_PROMPT
    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert result.model_calls == 1
    assert looked_from[1].distance_to(kitchen.inside_point()) < 0.25
    assert all(full_house().room_at(point) == kitchen for point in looked_from[1:])
    assert world.pose() == COUNTER_STOP


class GoalRecorder(HouseWorld):
    def __init__(self, house: House, start: Point2D, faults: Faults | None = None) -> None:
        super().__init__(house, start, faults=faults)
        self.goals: list[Point2D] = []

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        self.goals.append(Point2D(goal.x, goal.y))
        return super().go_to(goal, timeout_s=timeout_s)


def test_with_rooms_only_a_rated_search_visits_each_room_and_only_its_furniture() -> None:
    house = full_house()
    world = GoalRecorder(house, START)

    result = rated_search(world, rooms_map(), "Spaceship", ScriptedModel([[give_ratings({})]]))

    room_points = {room.inside_point() for room in house.rooms}
    furniture = {
        item.position
        for item in house.items
        if item.holder_id is None and item.kind in FURNITURE_KINDS
    }
    assert result.stop is Stop.GAVE_UP
    assert room_points <= set(world.goals)
    assert set(world.goals) <= room_points | furniture
    assert all(world.goals.count(point) == 2 for point in room_points)
    assert max(Counter(world.goals).values()) == 2


def test_with_rooms_only_a_rated_search_skips_furniture_that_an_earlier_look_saw_up_close() -> None:
    house = next(iter(read_houses(SAMPLE_FILE)))
    start = Point2D(0.125, 0.125)
    near_start = [
        item.position
        for item in house.items
        if item.holder_id is None
        and item.kind in FURNITURE_KINDS
        and start.distance_to(item.position) <= 1.5
    ]
    world = GoalRecorder(house, start)

    result = rated_search(
        world,
        House(house.rooms, house.openings, ()),
        "Spaceship",
        ScriptedModel([[give_ratings({})]]),
    )

    second_round = next(i for i, goal in enumerate(world.goals) if goal in world.goals[:i])
    assert near_start
    assert result.stop is Stop.GAVE_UP
    assert not set(near_start) & set(world.goals[:second_round])
    assert set(near_start) <= set(world.goals[second_round:])


def test_with_rooms_only_a_rated_search_visits_furniture_only_in_the_room_where_it_stands() -> None:
    bed_2 = next(item for item in known_map().items if item.kind == "Bed" and item.position.x > 16)
    car = CountingCar(NavStatus.ARRIVED, (Detection("Bed", bed_2.position),))

    result = rated_search(car, rooms_map(), "Spaceship", ScriptedModel([[give_ratings({})]]))

    bed_goal = Pose2D(bed_2.position.x, bed_2.position.y)
    assert result.stop is Stop.GAVE_UP
    assert car.goals.count(bed_goal) == 2
    assert len(car.goals) == 2 * (len(full_house().rooms) + 1)


def test_with_rooms_only_the_model_rates_room_names_and_a_furniture_name_is_an_error() -> None:
    script: list[Turn] = [[give_ratings({"Bed_1": 5})], [give_ratings({" kitchen_1 ": 9})]]

    result = rated_search(
        HouseWorld(full_house(), START), rooms_map(), "CoffeeMachine", ScriptedModel(script)
    )

    assert result_texts(result.transcript)[0] == (
        "error",
        (
            "Error: Nothing to rate has the name 'Bed_1'. Names to rate: Kitchen_1, "
            "LivingRoom_1, LivingRoom_2, Bathroom_1, Bedroom_1, Bedroom_2, Bedroom_3."
        ),
    )
    assert result.stop is Stop.FOUND


class CountingCar:
    def __init__(
        self,
        status: NavStatus,
        detections: tuple[Detection, ...] = (),
        *,
        looks: list[tuple[Detection, ...]] | None = None,
    ) -> None:
        self.status = status
        self.detections = detections
        self.scripted_looks = list(looks or [])
        self.goals: list[Pose2D] = []
        self.looks = 0

    def pose(self) -> Pose2D:
        return Pose2D(START.x, START.y)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        self.goals.append(goal)
        return NavResult(self.status, self.pose(), timeout_s)

    def look_around(self) -> tuple[Detection, ...]:
        self.looks += 1
        return self.scripted_looks.pop(0) if self.scripted_looks else self.detections


def first_text(model: ScriptedModel) -> str:
    return model.requests[0].messages[0]["content"][0].get("text", "")


LAPTOP_SEEN = Sighting("Laptop", Point2D(3.37, 5.36))


def test_with_memory_the_first_message_gives_only_the_sightings_of_the_target_kind() -> None:
    machine = Sighting("CoffeeMachine", coffee_machine().position)
    without, with_no_target, with_the_target = (ScriptedModel(["I stop."]) for _ in range(3))
    house = known_map()

    search(HouseWorld(full_house(), START), house, "CoffeeMachine", without)
    search(
        HouseWorld(full_house(), START),
        house,
        "CoffeeMachine",
        with_no_target,
        memory=[LAPTOP_SEEN],
    )
    search(
        HouseWorld(full_house(), START),
        house,
        "CoffeeMachine",
        with_the_target,
        memory=[LAPTOP_SEEN, machine],
    )

    assert first_text(with_no_target) == first_text(without)
    assert first_text(with_the_target) == (
        f"{first_text(without)}\n"
        "\n"
        "In an earlier search, the car saw:\n"
        "  CoffeeMachine at (5.22, 10.35), next to CounterTop_1."
    )


def test_with_rooms_only_a_sighting_in_the_first_message_names_its_room() -> None:
    model = ScriptedModel(["I stop."])
    memory = [Sighting("CoffeeMachine", coffee_machine().position)]

    search(HouseWorld(full_house(), START), rooms_map(), "CoffeeMachine", model, memory=memory)

    assert first_text(model).endswith(
        "In an earlier search, the car saw:\n  CoffeeMachine at (5.22, 10.35), in Kitchen_1."
    )


def test_the_system_prompt_says_that_a_sighting_can_be_old() -> None:
    assert (
        "The first message can say where the car saw the object in an earlier search. The object "
        "can be gone since then. Look there first, and when it is not there, search on."
    ) in SYSTEM_PROMPT


def test_with_memory_a_rated_search_drives_to_the_sighting_first_and_finds_the_target() -> None:
    world = GoalRecorder(full_house(), START)
    machine = coffee_machine().position
    model = ScriptedModel([[give_ratings({"Bed_2": 10})]])

    result = rated_search(
        world,
        known_map(),
        "CoffeeMachine",
        model,
        memory=[LAPTOP_SEEN, Sighting("CoffeeMachine", machine)],
    )

    assert result.found == coffee_machine()
    assert result.stop is Stop.FOUND
    assert world.goals == [machine]
    assert len(world.look_steps) == 3
    assert "earlier search" not in first_text(model)


def test_with_memory_a_rated_search_goes_on_when_the_target_has_moved_away() -> None:
    house = full_house()
    old = next(item for item in house.items if item.kind == "CoffeeMachine")
    table = next(item for item in house.items if item.id == "DiningTable|3|1|0")
    moved = replace(old, position=Point2D(3.2, 5.1), room_id=table.room_id, holder_id=table.id)
    world = GoalRecorder(
        House(house.rooms, house.openings, (*(i for i in house.items if i != old), moved)), START
    )

    result = rated_search(
        world,
        known_map(),
        "CoffeeMachine",
        ScriptedModel([[give_ratings({})]]),
        memory=[Sighting("CoffeeMachine", old.position)],
    )

    assert result.found == Detection("CoffeeMachine", moved.position)
    assert result.stop is Stop.FOUND
    assert world.goals[0] == old.position
    assert len(world.goals) > 1
