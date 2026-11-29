import pytest
from car_agent import (
    EXPLORE_PROMPT,
    HomeNotes,
    ScriptedModel,
    SearchResult,
    Stop,
    ToolCall,
    Turn,
    explore,
)
from car_core import Detection, House, Item, NavResult, NavStatus, Opening, Point2D, Pose2D, Room
from car_sim import MappingWorld
from strands.types.content import Messages
from strands.types.tools import ToolResult

KITCHEN = Room(
    "kitchen",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
LIVING_ROOM = Room(
    "living",
    "LivingRoom",
    (Point2D(4.0, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 4.0), Point2D(4.0, 4.0)),
)
DOOR = Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
COUNTER = Item("CounterTop|1", "CounterTop", Point2D(1.0, 3.5), 0.45, "kitchen")
MUG = Item("Mug|1", "Mug", Point2D(1.1, 3.6), 0.95, "kitchen", holder_id="CounterTop|1")
SOFA = Item("Sofa|1", "Sofa", Point2D(6.0, 2.0), 0.4, "living")
REMOTE = Item("RemoteControl|1", "RemoteControl", Point2D(6.1, 2.1), 0.5, "living", "Sofa|1")
START = Point2D(1.1, 2.1)
LOOK = ToolCall("look_around", {})
GIVE_UP = ToolCall("give_up", {"reason": "It is not here."})


def go_to(place: str) -> ToolCall:
    return ToolCall("go_to", {"place": place})


def name_area(area: str, kind: str) -> ToolCall:
    return ToolCall("name_area", {"area": area, "room_kind": kind})


def report_found(name: str) -> ToolCall:
    return ToolCall("report_found", {"name": name})


def house(*openings: Opening) -> House:
    return House((KITCHEN, LIVING_ROOM), openings, (COUNTER, MUG, SOFA, REMOTE))


def run(
    script: list[Turn], car: MappingWorld | None = None, notes: HomeNotes | None = None
) -> tuple[SearchResult, ScriptedModel, HomeNotes]:
    model = ScriptedModel(script)
    notes = HomeNotes() if notes is None else notes
    car = MappingWorld(house(DOOR), START) if car is None else car
    return explore(car, "RemoteControl", model, notes=notes), model, notes


def tool_results(transcript: Messages) -> list[ToolResult]:
    return [
        block["toolResult"]
        for message in transcript
        for block in message["content"]
        if "toolResult" in block
    ]


def texts(transcript: Messages) -> list[str]:
    return [result["content"][0].get("text", "") for result in tool_results(transcript)]


def first_text(model: ScriptedModel) -> str:
    return model.requests[0].messages[0]["content"][0].get("text", "")


def test_the_model_gets_the_explore_prompt_five_tools_and_the_map_in_the_first_message() -> None:
    _, model, _ = run([[GIVE_UP]])

    request = model.requests[0]
    assert request.system_prompt == EXPLORE_PROMPT
    assert [spec["name"] for spec in request.tool_specs] == [
        "go_to",
        "look_around",
        "name_area",
        "report_found",
        "give_up",
    ]
    assert first_text(model).splitlines() == [
        "Find: RemoteControl",
        "",
        "The car is at (1.12, 2.12) in Area_1.",
        "",
        "What the car knows of this home, with positions in metres (x, y):",
        "Area_1",
        "  (the notes have no thing here)",
        "Area_2",
        "  (the notes have no thing here)",
        "",
        "Areas: Area_1, Area_2.",
        "Open frontiers:",
        "  Frontier_1 (5.88, 2.62) in Area_2, 8.25 m wide",
    ]


def test_a_search_drives_to_a_frontier_names_the_areas_and_reports_the_target() -> None:
    result, _, notes = run(
        [
            [LOOK],
            [name_area("Area_1", "kitchen"), go_to("Sofa_1")],
            [LOOK, LOOK],
            [report_found("RemoteControl_1")],
        ]
    )

    assert result.stop is Stop.FOUND
    assert result.found == Detection("RemoteControl", REMOTE.position)
    assert notes.room_kinds == {"area_1": "Kitchen"}
    assert Detection("CounterTop", COUNTER.position) in notes.seen
    outputs = texts(result.transcript)
    assert outputs[0] == (
        "The car sees 3 things: CounterTop_1 in Area_1, Mug_1 in Area_1, Sofa_1 in Area_2."
    )
    assert outputs[1] == "Recorded: Area_1 is a Kitchen."
    assert outputs[2].startswith(
        "Arrived at Sofa_1. The car is at (5.88, 1.88) in Area_2. The drive took"
    )
    assert "Areas: Area_1 (Kitchen), Area_2." in outputs[2]


def test_the_notes_of_a_first_find_start_the_second_find() -> None:
    car = MappingWorld(house(DOOR), START)
    _, _, notes = run([[LOOK, name_area("Area_1", "Kitchen")], [GIVE_UP]], car)

    _, model, _ = run([[GIVE_UP]], car, notes)

    lines = first_text(model).splitlines()
    assert lines[2] == "The car is at (1.12, 2.12) in Area_1 (Kitchen)."
    assert lines[5:9] == [
        "Area_1 (Kitchen)",
        "  CounterTop_1 (1.00, 3.50)",
        "  Mug_1 (1.10, 3.60)",
        "Area_2",
    ]
    assert "  Sofa_1 (6.00, 2.00)" in lines


def test_a_place_name_that_the_map_does_not_know_is_an_error_that_lists_the_kinds_of_places() -> (
    None
):
    result, _, _ = run([[go_to("Garage_1")], [GIVE_UP]])

    error = tool_results(result.transcript)[0]
    assert error["status"] == "error"
    assert "Use a frontier, an area, or a thing that a message named" in str(error["content"])


@pytest.mark.parametrize(
    ("call", "text"),
    [
        (name_area("Area_9", "Kitchen"), "No area has the name 'Area_9'. Areas: area_1, area_2."),
        (name_area("Area_1", "Garage"), "'Garage' is not a room kind. Use one of: Kitchen"),
    ],
)
def test_a_wrong_area_or_room_kind_is_an_error_and_records_nothing(
    call: ToolCall, text: str
) -> None:
    result, _, notes = run([[call], [GIVE_UP]])

    error = tool_results(result.transcript)[0]
    assert error["status"] == "error"
    assert text in str(error["content"])
    assert notes.room_kinds == {}


def test_an_area_can_be_named_by_its_name_in_any_case() -> None:
    _, _, notes = run([[name_area(" area_2 ", "LIVINGROOM")], [GIVE_UP]])

    assert notes.room_kinds == {"area_2": "LivingRoom"}


def test_a_report_needs_two_looks_in_this_find() -> None:
    car = MappingWorld(house(DOOR), Point2D(6.1, 2.1))
    result, _, _ = run([[LOOK], [report_found("RemoteControl_1")], [GIVE_UP]], car)

    assert result.stop is Stop.GAVE_UP
    assert "Only one look returned RemoteControl_1" in texts(result.transcript)[1]


def test_with_no_door_the_whole_map_is_one_area_and_no_frontier_is_open() -> None:
    _, model, _ = run([[GIVE_UP]], MappingWorld(house(), START))

    assert first_text(model).splitlines()[-2:] == [
        "Areas: Area_1.",
        "No frontier is open: the car has seen each part of the home it can reach.",
    ]


class StatusCar(MappingWorld):
    def __init__(self, status: NavStatus) -> None:
        super().__init__(house(DOOR), START)
        self._status = status

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        super().go_to(goal, timeout_s=timeout_s)
        return NavResult(self._status, self.pose(), 1.0)


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (
            NavStatus.BLOCKED,
            (
                "The car could not reach Area_2 on the map that it has, and it stopped at the "
                "nearest point."
            ),
        ),
        (NavStatus.TIMED_OUT, "The car did not reach Area_2 in time and stopped on the way."),
    ],
)
def test_a_drive_that_fails_says_so(status: NavStatus, text: str) -> None:
    result, _, _ = run([[go_to("Area_2")], [GIVE_UP]], StatusCar(status))

    assert texts(result.transcript)[0].startswith(text)


def test_a_noted_thing_outside_the_map_is_listed_as_outside_the_map() -> None:
    far_sofa = Item("Sofa|2", "Sofa", Point2D(30.0, 30.0), 0.4, "living")
    car = MappingWorld(House((KITCHEN, LIVING_ROOM), (DOOR,), (far_sofa,)), START)
    notes = HomeNotes()
    notes.seen[Detection("Sofa", far_sofa.position)] = None

    _, model, _ = run([[GIVE_UP]], car, notes)

    lines = first_text(model).splitlines()
    assert lines[lines.index("Outside the map") + 1] == "  Sofa_1 (30.00, 30.00)"


def test_a_look_in_an_earlier_find_does_not_count_for_a_report() -> None:
    car = MappingWorld(house(DOOR), Point2D(6.1, 2.1))
    _, _, notes = run([[LOOK, LOOK], [GIVE_UP]], car)

    result, model, _ = run([[report_found("RemoteControl_1")], [GIVE_UP]], car, notes)

    assert "  RemoteControl_1 (6.10, 2.10)" in first_text(model)
    assert texts(result.transcript)[0] == (
        "Error: No look returned 'RemoteControl_1'. Report only a thing that a look returned."
    )
    assert result.stop is Stop.GAVE_UP


def test_a_scripted_turn_can_hold_text_and_tool_calls() -> None:
    result, _, _ = run([["I look first.", LOOK], ["It is not here.", GIVE_UP]])

    first_reply = result.transcript[1]["content"]
    assert first_reply[0].get("text") == "I look first."
    assert first_reply[1].get("toolUse", {}).get("name") == "look_around"
    assert result.stop is Stop.GAVE_UP


def test_a_scripted_turn_of_text_only_ends_the_turn() -> None:
    result, _, _ = run([["I am done.", "No tool."]])

    assert result.stop is Stop.NO_REPORT
