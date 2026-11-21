import pytest
from car_agent import Robot, RobotTools
from car_core import Localizer, Navigator, Place, PlaceRegistry, Pose2D, Speaker
from car_sim import FakeWorld, SimLocalizer, SimNavigator, SimSpeaker

DOCK = Pose2D(0.0, 0.0)
KITCHEN = Place("kitchen", Pose2D(6.0, 0.0))
LIVING_ROOM = Place("living room", Pose2D(0.0, 4.0))
BEDROOM = Place("bedroom", Pose2D(-3.0, -4.0))
SPEED_MPS = 0.5


def make_house(nav_timeout_s: float = 60.0) -> tuple[FakeWorld, RobotTools]:
    world = FakeWorld(DOCK, speed_mps=SPEED_MPS)
    nav: Navigator = SimNavigator(world)
    localizer: Localizer = SimLocalizer(world)
    speaker: Speaker = SimSpeaker(world)
    robot = Robot(
        navigator=nav,
        localizer=localizer,
        speaker=speaker,
        places=PlaceRegistry([KITCHEN, LIVING_ROOM, BEDROOM]),
    )
    return world, RobotTools(robot, nav_timeout_s=nav_timeout_s)


def test_go_to_the_kitchen_arrives() -> None:
    world, tools = make_house()

    result = tools.go_to("Kitchen")

    travel_time = DOCK.distance_to(KITCHEN.pose) / SPEED_MPS
    assert result["ok"] is True
    assert result["status"] == "arrived"
    assert result["duration_s"] == pytest.approx(travel_time)
    assert world.clock.now() == pytest.approx(travel_time)
    position = tools.get_position()
    assert position["x"] == pytest.approx(6.0)
    assert position["y"] == pytest.approx(0.0)
    assert position["nearest_place"] == "kitchen"
    assert position["distance_m"] == pytest.approx(0.0)


def test_a_blocked_goal_leaves_the_car_where_it_is() -> None:
    world, tools = make_house()
    world.block(LIVING_ROOM.pose)

    result = tools.go_to("living room")

    assert result["ok"] is False
    assert result["status"] == "blocked"
    assert result["duration_s"] == 0.0
    assert world.pose == DOCK
    assert world.clock.now() == 0.0


def test_a_long_trip_times_out_part_of_the_way() -> None:
    world, tools = make_house(nav_timeout_s=4.0)

    result = tools.go_to("kitchen")

    assert result["ok"] is False
    assert result["status"] == "timed_out"
    assert result["duration_s"] == pytest.approx(4.0)
    assert world.clock.now() == pytest.approx(4.0)
    position = tools.get_position()
    assert position["x"] == pytest.approx(2.0)
    assert position["y"] == pytest.approx(0.0)
    assert position["nearest_place"] == "kitchen"
    assert position["distance_m"] == pytest.approx(4.0)


def test_an_unknown_place_lists_the_known_places() -> None:
    world, tools = make_house()

    result = tools.go_to("garage")

    assert result["ok"] is False
    assert result["status"] == "unknown_place"
    assert result["known_places"] == ["bedroom", "kitchen", "living room"]
    assert world.pose == DOCK
    assert world.clock.now() == 0.0


def test_the_car_can_visit_rooms_one_after_another_and_report_it() -> None:
    world, tools = make_house()

    assert tools.go_to("bedroom")["ok"] is True
    assert tools.say("I am in the bedroom.")["ok"] is True
    assert tools.go_to("living room")["ok"] is True

    expected_time = (
        DOCK.distance_to(BEDROOM.pose) + BEDROOM.pose.distance_to(LIVING_ROOM.pose)
    ) / SPEED_MPS
    assert world.clock.now() == pytest.approx(expected_time)
    assert world.spoken == ["I am in the bedroom."]
    assert tools.get_position()["nearest_place"] == "living room"
