import math
from itertools import pairwise
from pathlib import Path

import pytest
from car_core import (
    Detection,
    House,
    Item,
    Localizer,
    Navigator,
    NavStatus,
    Observer,
    Opening,
    Point2D,
    Pose2D,
    Room,
)
from car_sim import HouseWorld, NavGrid, read_houses

SAMPLE_FILE = Path(__file__).parent / "data" / "procthor_sample.jsonl"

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
TABLE = Item("DiningTable|1", "DiningTable", Point2D(2.0, 3.5), 0.4, "kitchen")
MUG = Item("Mug|1", "Mug", Point2D(2.1, 3.6), 0.85, "kitchen", holder_id="DiningTable|1")
SOFA = Item("Sofa|1", "Sofa", Point2D(7.0, 3.5), 0.4, "living")
LAMP_BEHIND_THE_WALL = Item("FloorLamp|1", "FloorLamp", Point2D(4.4, 2.6), 0.9, "living")

IN_KITCHEN = Point2D(1.1, 3.6)
KITCHEN_CELL_CENTRE = Point2D(1.125, 3.625)
TWO_METRES_ALONG = Pose2D(3.1, 3.6)
IN_LIVING_ROOM = Pose2D(7.1, 3.6, yaw=1.0)
FAR_OUTSIDE = Point2D(50.0, 50.0)
SPEED_MPS = 0.25
LONG_TIMEOUT_S = 600.0


def two_rooms(*openings: Opening) -> House:
    return House(
        rooms=(KITCHEN, LIVING_ROOM),
        openings=openings,
        items=(TABLE, MUG, SOFA, LAMP_BEHIND_THE_WALL),
    )


def world_with_a_door() -> HouseWorld:
    return HouseWorld(two_rooms(DOOR), IN_KITCHEN, speed_mps=SPEED_MPS)


def test_the_house_world_fits_the_ports_of_the_car() -> None:
    world = world_with_a_door()
    navigator: Navigator = world
    localizer: Localizer = world
    observer: Observer = world

    assert navigator.go_to(TWO_METRES_ALONG, timeout_s=LONG_TIMEOUT_S).status is NavStatus.ARRIVED
    assert localizer.pose() == Pose2D(3.125, 3.625)
    assert Detection("DiningTable", TABLE.position) in observer.look_around()


def test_the_car_starts_at_the_centre_of_the_cell_of_its_start_point() -> None:
    world = world_with_a_door()

    assert world.pose() == Pose2D(KITCHEN_CELL_CENTRE.x, KITCHEN_CELL_CENTRE.y, yaw=0.0)
    assert world.trail == [KITCHEN_CELL_CENTRE]
    assert world.distance_driven == 0.0
    assert world.clock.now() == 0.0


def test_a_start_outside_the_house_is_an_error() -> None:
    with pytest.raises(ValueError, match="not on the floor"):
        HouseWorld(two_rooms(DOOR), FAR_OUTSIDE)


@pytest.mark.parametrize("setting", ["speed_mps", "turn_rate_radps", "sight_range"])
@pytest.mark.parametrize("value", [0.0, -1.0])
def test_the_speed_the_turn_rate_and_the_sight_range_must_be_positive(
    setting: str, value: float
) -> None:
    with pytest.raises(ValueError, match="greater than 0"):
        HouseWorld(two_rooms(DOOR), IN_KITCHEN, **{setting: value})


@pytest.mark.parametrize("timeout_s", [0.0, -5.0])
def test_go_to_rejects_a_timeout_that_is_not_positive(timeout_s: float) -> None:
    world = world_with_a_door()

    with pytest.raises(ValueError, match="greater than 0"):
        world.go_to(TWO_METRES_ALONG, timeout_s=timeout_s)


def test_a_drive_in_one_room_takes_the_path_length_divided_by_the_speed() -> None:
    world = world_with_a_door()

    result = world.go_to(TWO_METRES_ALONG, timeout_s=LONG_TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == Pose2D(3.125, 3.625)
    assert result.duration_s == pytest.approx(2.0 / SPEED_MPS)
    assert world.clock.now() == pytest.approx(2.0 / SPEED_MPS)
    assert world.distance_driven == pytest.approx(2.0)


def test_a_drive_to_the_next_room_goes_through_the_door_and_takes_the_goal_yaw() -> None:
    house = two_rooms(DOOR)
    world = HouseWorld(house, IN_KITCHEN, speed_mps=SPEED_MPS)
    path_length = NavGrid(house).path_length(IN_KITCHEN, Point2D(7.1, 3.6))

    result = world.go_to(IN_LIVING_ROOM, timeout_s=LONG_TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == Pose2D(7.125, 3.625, yaw=1.0)
    assert path_length is not None
    assert path_length > 6.0
    assert world.distance_driven == pytest.approx(path_length)
    door_steps = [(start, end) for start, end in pairwise(world.trail) if start.x < 4.0 < end.x]
    assert len(door_steps) == 1
    assert all(DOOR.start.y < point.y < DOOR.end.y for point in door_steps[0])


def test_the_trail_holds_each_cell_centre_that_the_car_passed() -> None:
    world = world_with_a_door()

    world.go_to(IN_LIVING_ROOM, timeout_s=LONG_TIMEOUT_S)

    path = NavGrid(two_rooms(DOOR)).path(IN_KITCHEN, Point2D(7.1, 3.6))
    assert path is not None
    assert world.trail == list(path)


def test_a_goal_in_the_cell_of_the_car_arrives_with_no_drive() -> None:
    world = world_with_a_door()

    result = world.go_to(Pose2D(1.15, 3.65, yaw=2.0), timeout_s=LONG_TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert result.duration_s == 0.0
    assert result.final_pose == Pose2D(KITCHEN_CELL_CENTRE.x, KITCHEN_CELL_CENTRE.y, yaw=2.0)
    assert world.distance_driven == 0.0


@pytest.mark.parametrize("goal", [IN_LIVING_ROOM, Pose2D(FAR_OUTSIDE.x, FAR_OUTSIDE.y)])
def test_a_goal_with_no_path_is_blocked_and_the_car_stays(goal: Pose2D) -> None:
    world = HouseWorld(two_rooms(), IN_KITCHEN, speed_mps=SPEED_MPS)

    result = world.go_to(goal, timeout_s=LONG_TIMEOUT_S)

    assert result.status is NavStatus.BLOCKED
    assert result.duration_s == 0.0
    assert result.final_pose == Pose2D(KITCHEN_CELL_CENTRE.x, KITCHEN_CELL_CENTRE.y)
    assert world.clock.now() == 0.0
    assert world.trail == [KITCHEN_CELL_CENTRE]


def test_a_timeout_stops_the_car_at_the_last_cell_that_it_reached_in_time() -> None:
    world = world_with_a_door()
    enough_for_four_cells_s = 4.6

    result = world.go_to(TWO_METRES_ALONG, timeout_s=enough_for_four_cells_s)

    assert result.status is NavStatus.TIMED_OUT
    assert result.duration_s == enough_for_four_cells_s
    assert result.final_pose == Pose2D(2.125, 3.625, yaw=0.0)
    assert world.clock.now() == pytest.approx(enough_for_four_cells_s)
    assert world.distance_driven == pytest.approx(1.0)


def test_a_timeout_equal_to_the_drive_time_is_enough_to_arrive() -> None:
    three_cells_along = Pose2D(1.9, 3.6)
    speed_mps = 0.7
    world = HouseWorld(two_rooms(DOOR), IN_KITCHEN, speed_mps=speed_mps)

    result = world.go_to(three_cells_along, timeout_s=0.75 / speed_mps)

    assert speed_mps * (0.75 / speed_mps) < 0.75
    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == Pose2D(1.875, 3.625)


def test_a_timed_out_drive_points_along_its_last_step() -> None:
    world = world_with_a_door()

    result = world.go_to(Pose2D(1.1, 1.1), timeout_s=4.6)

    assert result.status is NavStatus.TIMED_OUT
    assert result.final_pose.yaw == pytest.approx(-math.pi / 2)


def test_a_second_go_to_finishes_a_drive_that_timed_out() -> None:
    world = world_with_a_door()

    world.go_to(TWO_METRES_ALONG, timeout_s=4.6)
    result = world.go_to(TWO_METRES_ALONG, timeout_s=LONG_TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert result.duration_s == pytest.approx(1.0 / SPEED_MPS)
    assert world.distance_driven == pytest.approx(2.0)
    assert world.clock.now() == pytest.approx(4.6 + 1.0 / SPEED_MPS)


def test_a_look_around_returns_the_items_in_range() -> None:
    world = world_with_a_door()

    assert world.look_around() == (
        Detection("DiningTable", TABLE.position),
        Detection("Mug", MUG.position),
    )


def test_a_look_around_returns_an_item_through_the_door_and_not_through_the_wall() -> None:
    lamp = Detection("FloorLamp", LAMP_BEHIND_THE_WALL.position)
    next_to_the_wall = HouseWorld(two_rooms(DOOR), Point2D(3.6, 3.6))
    next_to_the_door = HouseWorld(two_rooms(DOOR), Point2D(3.6, 2.1))

    assert next_to_the_wall.pose().distance_to(Pose2D(4.4, 2.6)) < 1.5
    assert lamp not in next_to_the_wall.look_around()
    assert lamp in next_to_the_door.look_around()


def test_a_look_around_takes_one_full_turn_and_does_not_move_the_car() -> None:
    world = HouseWorld(two_rooms(DOOR), IN_KITCHEN, turn_rate_radps=0.5)
    pose_before = world.pose()

    world.look_around()

    assert world.clock.now() == pytest.approx(4 * math.pi)
    assert world.pose() == pose_before
    assert world.distance_driven == 0.0


def test_each_look_records_the_step_of_the_trail_where_the_car_stood() -> None:
    world = world_with_a_door()

    world.look_around()
    world.go_to(TWO_METRES_ALONG, timeout_s=LONG_TIMEOUT_S)
    world.look_around()

    assert world.look_steps == [0, len(world.trail) - 1]
    assert world.trail[world.look_steps[1]] == Point2D(3.125, 3.625)


def test_a_shorter_sight_range_sees_less_but_still_sees_the_furniture_of_the_room() -> None:
    world = HouseWorld(two_rooms(DOOR), IN_KITCHEN, sight_range=0.5)

    assert world.look_around() == (Detection("DiningTable", TABLE.position),)


def test_in_a_sample_house_the_car_drives_to_a_remote_control_and_sees_it() -> None:
    house = list(read_houses(SAMPLE_FILE))[2]
    remote = next(item for item in house.items if item.kind == "RemoteControl")
    start = next(item for item in house.items if item.room_id != remote.room_id).position
    world = HouseWorld(house, start)

    before = world.look_around()
    result = world.go_to(Pose2D(remote.position.x, remote.position.y), timeout_s=LONG_TIMEOUT_S)
    after = world.look_around()

    assert Detection("RemoteControl", remote.position) not in before
    assert result.status is NavStatus.ARRIVED
    assert Detection("RemoteControl", remote.position) in after
    assert world.clock.now() == pytest.approx(world.distance_driven / 0.3 + 4 * math.pi)
