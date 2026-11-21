import dataclasses

import pytest
from car_agent import Robot, RobotTools
from car_core import (
    Localizer,
    Navigator,
    NavResult,
    NavStatus,
    Place,
    PlaceRegistry,
    Pose2D,
    Speaker,
)

KITCHEN = Place("Kitchen", Pose2D(4.0, 0.0))
BEDROOM = Place("bedroom", Pose2D(0.0, 3.0))


class RecordingNavigator:
    def __init__(self, status: NavStatus) -> None:
        self.status = status
        self.calls: list[tuple[Pose2D, float]] = []

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        self.calls.append((goal, timeout_s))
        return NavResult(self.status, goal, duration_s=7.25)


class FixedLocalizer:
    def __init__(self, pose: Pose2D) -> None:
        self.current = pose

    def pose(self) -> Pose2D:
        return self.current


class RecordingSpeaker:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def say(self, text: str) -> None:
        self.lines.append(text)


def make_robot(
    *,
    navigator: Navigator | None = None,
    localizer: Localizer | None = None,
    speaker: Speaker | None = None,
    places: tuple[Place, ...] = (KITCHEN, BEDROOM),
) -> Robot:
    return Robot(
        navigator=navigator or RecordingNavigator(NavStatus.ARRIVED),
        localizer=localizer or FixedLocalizer(Pose2D(0.0, 0.0)),
        speaker=speaker or RecordingSpeaker(),
        places=PlaceRegistry(places),
    )


def test_robot_is_frozen() -> None:
    robot = make_robot()
    with pytest.raises(dataclasses.FrozenInstanceError):
        robot.places = PlaceRegistry([])  # pyright: ignore[reportAttributeAccessIssue]


def test_go_to_reports_ok_when_the_car_arrives() -> None:
    robot = make_robot(navigator=RecordingNavigator(NavStatus.ARRIVED))

    result = RobotTools(robot).go_to("kitchen")

    assert result == {
        "ok": True,
        "status": "arrived",
        "place": "Kitchen",
        "duration_s": pytest.approx(7.25),
        "known_places": ["bedroom", "kitchen"],
    }


@pytest.mark.parametrize(
    ("status", "expected_status"),
    [(NavStatus.BLOCKED, "blocked"), (NavStatus.TIMED_OUT, "timed_out")],
)
def test_go_to_reports_not_ok_when_the_car_does_not_arrive(
    status: NavStatus, expected_status: str
) -> None:
    robot = make_robot(navigator=RecordingNavigator(status))

    result = RobotTools(robot).go_to("kitchen")

    assert result == {
        "ok": False,
        "status": expected_status,
        "place": "Kitchen",
        "duration_s": pytest.approx(7.25),
        "known_places": ["bedroom", "kitchen"],
    }


def test_go_to_sends_the_place_pose_and_the_timeout_to_the_navigator() -> None:
    nav = RecordingNavigator(NavStatus.ARRIVED)

    RobotTools(make_robot(navigator=nav), nav_timeout_s=30.0).go_to("  KITCHEN ")

    assert nav.calls == [(KITCHEN.pose, 30.0)]


def test_go_to_uses_a_default_timeout_of_two_minutes() -> None:
    nav = RecordingNavigator(NavStatus.ARRIVED)

    RobotTools(make_robot(navigator=nav)).go_to("bedroom")

    assert nav.calls == [(BEDROOM.pose, 120.0)]


def test_go_to_an_unknown_place_does_not_move_and_lists_known_places() -> None:
    nav = RecordingNavigator(NavStatus.ARRIVED)

    result = RobotTools(make_robot(navigator=nav)).go_to("garage")

    assert result == {
        "ok": False,
        "status": "unknown_place",
        "place": "garage",
        "duration_s": 0.0,
        "known_places": ["bedroom", "kitchen"],
    }
    assert nav.calls == []


def test_get_position_rounds_to_two_decimals_and_names_the_nearest_place() -> None:
    robot = make_robot(localizer=FixedLocalizer(Pose2D(3.14159, 0.004, yaw=1.23456)))

    result = RobotTools(robot).get_position()

    assert result == {
        "x": 3.14,
        "y": 0.0,
        "yaw": 1.23,
        "nearest_place": "Kitchen",
        "distance_m": 0.86,
    }


def test_get_position_without_places_has_no_nearest_place() -> None:
    robot = make_robot(localizer=FixedLocalizer(Pose2D(1.0, 2.0)), places=())

    result = RobotTools(robot).get_position()

    assert result == {
        "x": 1.0,
        "y": 2.0,
        "yaw": 0.0,
        "nearest_place": None,
        "distance_m": None,
    }


def test_say_speaks_the_stripped_text() -> None:
    speaker = RecordingSpeaker()

    result = RobotTools(make_robot(speaker=speaker)).say("  On my way.  ")

    assert result == {"ok": True, "error": None}
    assert speaker.lines == ["On my way."]


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_say_rejects_blank_text_without_calling_the_speaker(text: str) -> None:
    speaker = RecordingSpeaker()

    result = RobotTools(make_robot(speaker=speaker)).say(text)

    assert result == {"ok": False, "error": "text is empty"}
    assert speaker.lines == []
