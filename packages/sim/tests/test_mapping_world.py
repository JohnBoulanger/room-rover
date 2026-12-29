from pathlib import Path

import pytest
from car_core import (
    Detection,
    ExplorerCar,
    House,
    Item,
    NavStatus,
    Opening,
    Point2D,
    Pose2D,
    Room,
)
from car_sim import (
    MappingWorld,
    NavGrid,
    SeenMap,
    frontier_groups,
    read_houses,
    scan,
    wall_between,
)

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
BEDROOM = Room(
    "bedroom",
    "Bedroom",
    (Point2D(8.0, 0.0), Point2D(12.0, 0.0), Point2D(12.0, 4.0), Point2D(8.0, 4.0)),
)
KITCHEN_DOOR = Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
BEDROOM_DOOR = Opening("living", "bedroom", Point2D(8.0, 1.5), Point2D(8.0, 2.5))
SOFA = Item("Sofa|1", "Sofa", Point2D(6.0, 2.0), 0.4, "living")
LAMP_BEHIND_THE_WALL = Item("FloorLamp|1", "FloorLamp", Point2D(4.4, 3.6), 0.9, "living")
BED = Item("Bed|1", "Bed", Point2D(10.0, 2.0), 0.4, "bedroom")
START = Point2D(1.1, 2.1)
IN_THE_BEDROOM = Point2D(10.1, 2.1)
LIVING_CELL_BEHIND_THE_WALL = (16, 14)
TIMEOUT_S = 600.0


def three_rooms(*openings: Opening) -> House:
    return House(
        rooms=(KITCHEN, LIVING_ROOM, BEDROOM),
        openings=openings,
        items=(SOFA, LAMP_BEHIND_THE_WALL, BED),
    )


def world() -> MappingWorld:
    return MappingWorld(three_rooms(KITCHEN_DOOR, BEDROOM_DOOR), START)


def cells_of(grid: NavGrid, room_id: str) -> set[tuple[int, int]]:
    return {
        grid.cell_of(centre)
        for centre in grid.centres()
        if grid.room_of(grid.cell_of(centre)) == room_id
    }


def test_a_scan_sees_its_room_and_through_the_door_but_not_behind_a_wall_or_beyond_its_range() -> (
    None
):
    house = three_rooms(KITCHEN_DOOR, BEDROOM_DOOR)
    grid = NavGrid(house)

    seen = scan(grid, grid.centre(grid.cell_of(START))).cells

    assert cells_of(grid, "kitchen") <= seen
    assert seen & cells_of(grid, "living")
    assert LIVING_CELL_BEHIND_THE_WALL not in seen
    assert not seen & cells_of(grid, "bedroom")


def test_a_scan_stops_at_a_wall_with_no_door_and_records_the_wall_it_hit() -> None:
    house = three_rooms()
    grid = NavGrid(house)

    seen = scan(grid, grid.centre(grid.cell_of(START)))

    assert seen.cells == cells_of(grid, "kitchen")
    assert wall_between((15, 8), (16, 8)) in seen.walls
    assert wall_between((0, 8), (-1, 8)) in seen.walls
    assert frontier_groups(seen.cells, seen.walls) == []


def test_the_world_maps_its_first_room_at_the_start_and_names_areas_in_the_order_seen() -> None:
    car: ExplorerCar = world()

    known = car.known_map()

    assert [area.id for area in known.areas] == ["area_1", "area_2"]
    assert car.area_at(START) == "area_1"
    assert car.area_at(SOFA.position) == "area_2"
    assert car.area_at(IN_THE_BEDROOM) is None
    assert known.frontiers
    assert {frontier.area_id for frontier in known.frontiers} == {"area_2"}


def test_the_point_of_a_seen_area_is_a_seen_cell_of_that_area() -> None:
    car = world()

    points = {area.id: area.point for area in car.known_map().areas}

    assert points["area_1"] == Point2D(1.875, 1.875)
    assert car.map.room_of_area("area_2") == "living"
    assert car.grid.cell_of(points["area_2"]) in car.map.cells


def test_the_map_does_not_change_when_a_part_of_the_house_that_no_scan_saw_changes() -> None:
    long_living_room = Room(
        "living",
        "LivingRoom",
        (Point2D(4.0, 0.0), Point2D(12.0, 0.0), Point2D(12.0, 4.0), Point2D(4.0, 4.0)),
    )
    short = world()
    long = MappingWorld(
        House(rooms=(KITCHEN, long_living_room), openings=(KITCHEN_DOOR,), items=(SOFA,)), START
    )

    assert dict(short.map.cells) == dict(long.map.cells)
    assert short.known_map() == long.known_map()


def test_a_drive_to_a_place_beyond_the_map_maps_the_way_and_arrives() -> None:
    car = world()

    result = car.go_to(Pose2D(IN_THE_BEDROOM.x, IN_THE_BEDROOM.y), timeout_s=TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert car.grid.cell_of(Point2D(result.final_pose.x, result.final_pose.y)) == car.grid.cell_of(
        IN_THE_BEDROOM
    )
    assert car.area_at(IN_THE_BEDROOM) == "area_3"
    assert len(car.scans) > 2


def test_the_car_drives_only_on_cells_that_a_scan_saw_before() -> None:
    car = world()

    car.go_to(Pose2D(IN_THE_BEDROOM.x, IN_THE_BEDROOM.y), timeout_s=TIMEOUT_S)

    for index, point in enumerate(car.trail[1:], start=1):
        seen_before = {
            cell for scan in car.scans if scan.trail_index < index for cell in scan.cells
        }
        assert car.grid.cell_of(point) in seen_before


def test_a_drive_to_a_room_behind_a_wall_stops_at_the_nearest_point_and_is_blocked() -> None:
    car = MappingWorld(three_rooms(), START)

    result = car.go_to(Pose2D(6.1, 2.1), timeout_s=TIMEOUT_S)

    assert result.status is NavStatus.BLOCKED
    assert result.final_pose == Pose2D(3.875, 2.125)


def test_a_drive_to_a_point_off_the_floor_is_blocked_with_no_drive() -> None:
    car = world()

    result = car.go_to(Pose2D(50.0, 50.0), timeout_s=TIMEOUT_S)

    assert result.status is NavStatus.BLOCKED
    assert car.distance_driven == 0.0


def test_a_drive_that_runs_out_of_time_stops_on_the_way_and_scans_there() -> None:
    car = world()

    result = car.go_to(Pose2D(IN_THE_BEDROOM.x, IN_THE_BEDROOM.y), timeout_s=10.0)

    assert result.status is NavStatus.TIMED_OUT
    assert car.distance_driven <= 10.0 * 0.3
    assert car.scans[-1].trail_index == len(car.trail) - 1


@pytest.mark.parametrize("timeout_s", [0.0, -1.0])
def test_a_timeout_that_is_not_positive_is_an_error(timeout_s: float) -> None:
    with pytest.raises(ValueError, match="greater than 0"):
        world().go_to(Pose2D(2.0, 2.0), timeout_s=timeout_s)


@pytest.mark.parametrize("scan_range", [0.0, -1.0])
def test_a_scan_range_that_is_not_positive_is_an_error(scan_range: float) -> None:
    with pytest.raises(ValueError, match="greater than 0"):
        MappingWorld(three_rooms(KITCHEN_DOOR), START, scan_range=scan_range)


def test_a_look_shows_furniture_through_a_door_and_not_behind_a_wall() -> None:
    car = world()

    seen = car.look_around()

    assert Detection("Sofa", SOFA.position) in seen
    assert Detection("FloorLamp", LAMP_BEHIND_THE_WALL.position) not in seen
    assert Detection("Bed", BED.position) not in seen


def test_distances_on_the_map_are_none_for_a_point_that_no_scan_saw() -> None:
    car = world()

    near, far = car.distances_on_map([Point2D(3.1, 2.1), IN_THE_BEDROOM])

    assert near == pytest.approx(2.0)
    assert far is None


def test_the_frontier_of_a_seen_room_is_its_door_and_a_seen_house_has_none() -> None:
    house = three_rooms(KITCHEN_DOOR)
    grid = NavGrid(house)
    from_the_kitchen = scan(grid, START).walls
    from_the_living_room = scan(grid, SOFA.position).walls

    groups = frontier_groups(cells_of(grid, "kitchen"), from_the_kitchen)

    assert groups == [[(15, 6), (15, 7), (15, 8), (15, 9)]]
    seen = cells_of(grid, "kitchen") | cells_of(grid, "living")
    assert frontier_groups(seen, from_the_kitchen | from_the_living_room) == []


def test_a_side_that_no_scan_hit_is_a_frontier_even_where_the_house_has_a_wall() -> None:
    grid = NavGrid(three_rooms(KITCHEN_DOOR))
    kitchen = cells_of(grid, "kitchen")

    groups = frontier_groups(kitchen, set())

    assert len(groups) == 1
    assert len(groups[0]) == 60
    assert {cell for cell in kitchen if 0 < cell[0] < 15 and 0 < cell[1] < 15}.isdisjoint(groups[0])


def test_a_frontier_of_one_cell_is_too_small_to_count() -> None:
    assert frontier_groups({(1, 1)}, set()) == []


def test_a_seen_map_keeps_the_first_area_of_a_room_and_skips_cells_off_the_floor() -> None:
    house = three_rooms(KITCHEN_DOOR)
    grid = NavGrid(house)
    seen = SeenMap(grid)

    seen.add([(20, 8), (1, 1), (200, 200), (20, 8)], [wall_between((1, 1), (0, 1))])

    assert dict(seen.cells) == {(20, 8): "area_1", (1, 1): "area_2"}
    assert set(seen.walls) == {((0, 1), (1, 1))}
    assert seen.area_of_room("living") == "area_1"
    assert seen.room_of_area("area_3") is None


def test_the_grid_passes_through_a_door_and_not_through_a_wall() -> None:
    grid = NavGrid(three_rooms(KITCHEN_DOOR))

    assert grid.can_pass((15, 7), (16, 7))
    assert not grid.can_pass((15, 12), (16, 12))
    assert grid.can_pass((1, 1), (2, 2))
    assert not grid.can_pass((15, 11), (16, 12))
    assert grid.cell_size == 0.25


def test_distances_within_use_only_the_allowed_cells() -> None:
    grid = NavGrid(three_rooms(KITCHEN_DOOR))

    distances, _ = grid.distances_within((1, 1), {(1, 1), (2, 1), (3, 1)})

    assert set(distances) == {(1, 1), (2, 1), (3, 1)}
    assert distances[(3, 1)] == pytest.approx(0.5)


def test_driving_to_the_nearest_frontier_maps_each_cell_of_a_sample_house() -> None:
    house = list(read_houses(SAMPLE_FILE))[2]
    car = MappingWorld(house, Point2D(9.375, 6.625))

    while frontiers := car.known_map().frontiers:
        distances = car.distances_on_map([frontier.position for frontier in frontiers])
        nearest = min(
            (distance, frontier.position)
            for distance, frontier in zip(distances, frontiers, strict=True)
            if distance is not None
        )[1]
        car.go_to(Pose2D(nearest.x, nearest.y), timeout_s=TIMEOUT_S)

    assert len(car.map.cells) == len(car.grid.centres())
    assert len(car.known_map().areas) == len(house.rooms)


@pytest.mark.slow
@pytest.mark.parametrize("house_index", [0, 1, 2])
def test_each_cell_that_a_scan_sees_is_joined_to_the_car_by_seen_cells(house_index: int) -> None:
    grid = NavGrid(list(read_houses(SAMPLE_FILE))[house_index])

    for eye in grid.centres()[::7]:
        seen = scan(grid, eye).cells
        reached, _ = grid.distances_within(grid.cell_of(eye), seen)
        assert set(reached) == seen


@pytest.mark.slow
@pytest.mark.parametrize("house_index", [0, 1, 2])
def test_each_wall_that_a_scan_records_is_a_side_that_the_car_cannot_cross(
    house_index: int,
) -> None:
    grid = NavGrid(list(read_houses(SAMPLE_FILE))[house_index])

    for eye in grid.centres()[::7]:
        for first, second in scan(grid, eye).walls:
            assert not grid.can_pass(first, second)
            assert not grid.can_pass(second, first)


def test_a_drive_to_a_seen_room_goes_into_that_room_and_not_to_the_near_side_of_a_wall() -> None:
    low_door = Opening("kitchen", "living", Point2D(4.0, 0.5), Point2D(4.0, 1.5))
    car = MappingWorld(three_rooms(low_door), Point2D(1.1, 1.1))
    goal = Pose2D(4.4, 3.6)
    assert car.area_at(Point2D(goal.x, goal.y)) == "area_2"
    assert car.grid.cell_of(Point2D(goal.x, goal.y)) not in car.map.cells

    result = car.go_to(goal, timeout_s=TIMEOUT_S)

    assert result.status is NavStatus.ARRIVED
    assert result.final_pose.x > 4.0
