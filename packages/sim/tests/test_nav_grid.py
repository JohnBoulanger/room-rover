import math
from itertools import pairwise
from pathlib import Path

import pytest
from car_core import House, Opening, Point2D, Room
from car_sim import NavGrid, read_houses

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
OPEN_WALL = Opening("kitchen", "living", Point2D(4.0, 0.0), Point2D(4.0, 4.0))
IN_KITCHEN = Point2D(1.1, 3.6)
IN_LIVING_ROOM = Point2D(7.1, 3.6)
FAR_OUTSIDE = Point2D(50.0, 50.0)


def two_rooms(*openings: Opening) -> House:
    return House(rooms=(KITCHEN, LIVING_ROOM), openings=openings, items=())


@pytest.mark.parametrize("cell_size", [0.0, -0.25])
def test_the_cell_size_must_be_positive(cell_size: float) -> None:
    with pytest.raises(ValueError, match="greater than 0"):
        NavGrid(two_rooms(DOOR), cell_size=cell_size)


def test_the_centres_are_the_cell_centres_of_the_floor_in_a_fixed_order() -> None:
    centres = NavGrid(House(rooms=(KITCHEN,), openings=(), items=()), cell_size=1.0).centres()

    assert len(centres) == 16
    assert centres[:5] == (
        Point2D(0.5, 0.5),
        Point2D(0.5, 1.5),
        Point2D(0.5, 2.5),
        Point2D(0.5, 3.5),
        Point2D(1.5, 0.5),
    )


def test_a_straight_path_in_one_room_has_the_straight_line_length() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path_length(Point2D(1.1, 1.1), Point2D(3.1, 1.1)) == pytest.approx(2.0)


def test_a_diagonal_path_uses_diagonal_steps() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path_length(Point2D(1.1, 1.1), Point2D(2.1, 2.1)) == pytest.approx(math.sqrt(2))


def test_a_path_to_the_same_cell_has_no_length() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path_length(Point2D(1.1, 1.1), Point2D(1.15, 1.15)) == 0.0


def test_an_open_wall_lets_the_path_go_straight_through() -> None:
    grid = NavGrid(two_rooms(OPEN_WALL))

    assert grid.path_length(IN_KITCHEN, IN_LIVING_ROOM) == pytest.approx(6.0)


def test_a_door_makes_the_path_longer_than_the_straight_line() -> None:
    grid = NavGrid(two_rooms(DOOR))

    ten_diagonal_steps = 10 * 0.25 * math.sqrt(2)
    fourteen_straight_steps = 14 * 0.25

    assert grid.path_length(IN_KITCHEN, IN_LIVING_ROOM) == pytest.approx(
        ten_diagonal_steps + fourteen_straight_steps
    )


def test_a_path_has_the_same_length_in_both_directions() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path_length(IN_LIVING_ROOM, IN_KITCHEN) == pytest.approx(
        grid.path_length(IN_KITCHEN, IN_LIVING_ROOM)
    )


def test_there_is_no_path_through_a_wall() -> None:
    grid = NavGrid(two_rooms())

    assert grid.path_length(IN_KITCHEN, IN_LIVING_ROOM) is None


def test_an_opening_between_other_rooms_does_not_help() -> None:
    door_to_a_bedroom = Opening("kitchen", "bedroom", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
    grid = NavGrid(two_rooms(door_to_a_bedroom))

    assert grid.path_length(IN_KITCHEN, IN_LIVING_ROOM) is None


def test_there_is_no_path_from_or_to_a_point_far_outside_the_house() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path_length(FAR_OUTSIDE, IN_KITCHEN) is None
    assert grid.path_length(IN_KITCHEN, FAR_OUTSIDE) is None


def test_a_point_next_to_a_wall_snaps_to_the_nearest_free_cell() -> None:
    shifted_kitchen = Room(
        "kitchen",
        "Kitchen",
        (Point2D(0.2, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.2, 4.0)),
    )
    grid = NavGrid(House(rooms=(shifted_kitchen,), openings=(), items=()))

    assert grid.snap_to_cell(Point2D(0.21, 1.1)) == (1, 4)
    assert grid.path_length(Point2D(0.21, 1.1), Point2D(1.1, 1.1)) == pytest.approx(0.75)


def test_a_point_snaps_to_a_cell_in_its_own_room() -> None:
    wide_kitchen = Room(
        "kitchen",
        "Kitchen",
        (Point2D(0.0, 0.0), Point2D(4.1, 0.0), Point2D(4.1, 4.0), Point2D(0.0, 4.0)),
    )
    narrow_living_room = Room(
        "living",
        "LivingRoom",
        (Point2D(4.1, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 4.0), Point2D(4.1, 4.0)),
    )
    grid = NavGrid(House(rooms=(wide_kitchen, narrow_living_room), openings=(), items=()))

    assert grid.snap_to_cell(Point2D(4.05, 1.1)) == (15, 4)


def test_a_path_runs_from_the_start_cell_to_the_goal_cell_in_single_steps() -> None:
    grid = NavGrid(two_rooms(DOOR))

    path = grid.path(IN_KITCHEN, IN_LIVING_ROOM)

    assert path is not None
    assert path[0] == Point2D(1.125, 3.625)
    assert path[-1] == Point2D(7.125, 3.625)
    steps = [start.distance_to(end) for start, end in pairwise(path)]
    assert all(
        step == pytest.approx(0.25) or step == pytest.approx(0.25 * math.sqrt(2)) for step in steps
    )
    assert sum(steps) == pytest.approx(grid.path_length(IN_KITCHEN, IN_LIVING_ROOM))


def test_a_path_changes_rooms_only_through_the_door() -> None:
    grid = NavGrid(two_rooms(DOOR))

    path = grid.path(IN_KITCHEN, IN_LIVING_ROOM)

    assert path is not None
    room_changes = [(start, end) for start, end in pairwise(path) if start.x < 4.0 < end.x]
    assert len(room_changes) == 1
    assert all(DOOR.start.y < point.y < DOOR.end.y for point in room_changes[0])


def test_a_path_to_the_same_cell_is_one_point() -> None:
    grid = NavGrid(two_rooms(DOOR))

    assert grid.path(Point2D(1.1, 1.1), Point2D(1.15, 1.15)) == (Point2D(1.125, 1.125),)


def test_there_is_no_path_where_there_is_no_path_length() -> None:
    assert NavGrid(two_rooms()).path(IN_KITCHEN, IN_LIVING_ROOM) is None
    assert NavGrid(two_rooms(DOOR)).path(FAR_OUTSIDE, IN_KITCHEN) is None
    assert NavGrid(two_rooms(DOOR)).path(IN_KITCHEN, FAR_OUTSIDE) is None


def test_reachable_rooms_follow_the_openings() -> None:
    assert NavGrid(two_rooms(DOOR)).reachable_rooms(IN_KITCHEN) == {"kitchen", "living"}
    assert NavGrid(two_rooms()).reachable_rooms(IN_KITCHEN) == {"kitchen"}
    assert NavGrid(two_rooms(DOOR)).reachable_rooms(FAR_OUTSIDE) == frozenset()


def test_every_room_of_each_sample_house_can_be_reached() -> None:
    for house in read_houses(SAMPLE_FILE):
        grid = NavGrid(house)
        start = house.items[0].position

        assert grid.reachable_rooms(start) == {room.id for room in house.rooms}


def test_a_door_in_a_wall_that_runs_through_cell_centres_can_be_crossed() -> None:
    kitchen = Room(
        "kitchen",
        "Kitchen",
        (Point2D(0.0, 0.0), Point2D(3.625, 0.0), Point2D(3.625, 4.0), Point2D(0.0, 4.0)),
    )
    living_room = Room(
        "living",
        "LivingRoom",
        (Point2D(3.625, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 4.0), Point2D(3.625, 4.0)),
    )
    door = Opening("kitchen", "living", Point2D(3.625, 1.5), Point2D(3.625, 2.5))
    grid = NavGrid(House(rooms=(kitchen, living_room), openings=(door,), items=()))

    assert grid.reachable_rooms(IN_KITCHEN) == {"kitchen", "living"}
