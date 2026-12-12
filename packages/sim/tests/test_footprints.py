import math
from itertools import pairwise
from typing import Any

import pytest
from car_core import House, Item, NavStatus, Opening, Point2D, Pose2D, Room
from car_sim import (
    CAR_CLEARANCE_M,
    HouseWorld,
    MappingWorld,
    NavGrid,
    asset_sizes,
    box_footprint,
    distance_to_footprint,
    footprint_of,
    load_house,
)

ROOM = Room(
    "bedroom",
    "Bedroom",
    (Point2D(0.0, 0.0), Point2D(6.0, 0.0), Point2D(6.0, 4.0), Point2D(0.0, 4.0)),
)
HALL = Room(
    "hall",
    "LivingRoom",
    (Point2D(6.0, 0.0), Point2D(9.0, 0.0), Point2D(9.0, 4.0), Point2D(6.0, 4.0)),
)
DOOR = Opening("bedroom", "hall", Point2D(6.0, 1.5), Point2D(6.0, 2.5))
BED_CENTRE = Point2D(3.0, 2.0)
BED = Item(
    "Bed|1",
    "Bed",
    BED_CENTRE,
    0.45,
    "bedroom",
    footprint=box_footprint(BED_CENTRE, (2.0, 0.9, 1.6), 0.0),
)
START = Point2D(0.6, 0.6)
OPPOSITE = Point2D(5.4, 3.4)
TOLERANCE = 1e-9
WALL_GAP_M = 0.1


def bedroom(*items: Item) -> House:
    return House(rooms=(ROOM, HALL), openings=(DOOR,), items=items)


def raw_object(asset_id: str, height: float, turn: float) -> dict[str, Any]:
    return {
        "id": "Thing|1",
        "assetId": asset_id,
        "position": {"x": 3.0, "y": height, "z": 2.0},
        "rotation": {"x": 0.0, "y": turn, "z": 0.0},
    }


def test_a_turn_of_a_quarter_swaps_the_width_and_the_depth_of_a_box() -> None:
    corners = box_footprint(Point2D(0.0, 0.0), (2.0, 0.5, 1.0), 270.0)

    xs = [corner.x for corner in corners]
    ys = [corner.y for corner in corners]
    assert max(xs) - min(xs) == pytest.approx(1.0)
    assert max(ys) - min(ys) == pytest.approx(2.0)


def test_the_distance_to_a_footprint_is_zero_inside_and_to_the_nearest_edge_outside() -> None:
    corners = box_footprint(Point2D(0.0, 0.0), (2.0, 0.5, 1.0), 0.0)

    assert distance_to_footprint(Point2D(0.3, 0.2), corners) == 0.0
    assert distance_to_footprint(Point2D(1.5, 0.0), corners) == pytest.approx(0.5)
    assert distance_to_footprint(Point2D(4.0, 4.5), corners) == pytest.approx(5.0)


def test_each_measured_asset_has_three_positive_sizes() -> None:
    sizes = asset_sizes()

    assert len(sizes) > 1000
    assert all(len(size) == 3 and min(size) >= 0 for size in sizes.values())


def test_a_thing_high_on_a_wall_or_an_unknown_asset_has_no_footprint() -> None:
    painting = "Wall_Decor_Painting_1"

    assert footprint_of(painting, Point2D(3.0, 2.0), 1.8, 0.0) == ()
    assert footprint_of("No_Such_Asset", Point2D(3.0, 2.0), 0.4, 0.0) == ()


def test_a_bed_from_a_house_file_gets_a_footprint_and_its_held_things_do_not() -> None:
    bed = next(asset for asset in asset_sizes() if asset.startswith("Bed_"))
    size = asset_sizes()[bed]
    record = raw_object(bed, size[1] / 2, 90.0)
    record["children"] = [{"id": "Pillow|1", "position": {"x": 3.0, "y": size[1] + 0.05, "z": 2.0}}]
    room_record: dict[str, Any] = {
        "id": "bedroom",
        "roomType": "Bedroom",
        "floorPolygon": [{"x": corner.x, "y": 0.0, "z": corner.y} for corner in ROOM.outline],
    }

    house_record: Any = {"rooms": [room_record], "walls": [], "doors": [], "objects": [record]}
    house = load_house(house_record)

    loaded_bed, pillow = house.items
    xs = [corner.x for corner in loaded_bed.footprint]
    assert max(xs) - min(xs) == pytest.approx(size[2])
    assert pillow.footprint == ()


def test_the_grid_keeps_the_car_clear_of_furniture() -> None:
    grid = NavGrid(bedroom(BED))

    blocked = grid.blocked_cells()
    assert blocked
    assert grid.is_blocked(BED_CENTRE)
    assert not grid.is_blocked(START)
    for centre in grid.centres():
        assert distance_to_footprint(centre, BED.footprint) >= CAR_CLEARANCE_M


def test_a_path_goes_around_the_bed() -> None:
    grid = NavGrid(bedroom(BED))

    path = grid.path(START, OPPOSITE)

    assert path is not None
    assert all(not grid.is_blocked(point) for point in path)
    for start, end in pairwise(path):
        middle = Point2D((start.x + end.x) / 2, (start.y + end.y) / 2)
        assert distance_to_footprint(middle, BED.footprint) > 0


def test_a_drive_to_the_bed_stops_beside_it_and_faces_it() -> None:
    world = HouseWorld(bedroom(BED), START)

    result = world.go_to(Pose2D(BED_CENTRE.x, BED_CENTRE.y), timeout_s=120.0)

    assert result.status is NavStatus.ARRIVED
    here = Point2D(result.final_pose.x, result.final_pose.y)
    gap = distance_to_footprint(here, BED.footprint)
    assert CAR_CLEARANCE_M <= gap <= CAR_CLEARANCE_M + 0.25
    facing = math.atan2(BED_CENTRE.y - here.y, BED_CENTRE.x - here.x)
    assert result.final_pose.yaw == pytest.approx(facing)
    assert all(distance_to_footprint(point, BED.footprint) > 0 for point in world.trail)


def test_the_path_length_to_furniture_is_the_path_to_the_stop_beside_it() -> None:
    grid = NavGrid(bedroom(BED))

    length = grid.path_length(START, BED_CENTRE)
    path = grid.path(START, BED_CENTRE)

    assert length is not None
    assert path is not None
    driven = sum(a.distance_to(b) for a, b in pairwise(path))
    assert length == pytest.approx(driven)


def test_a_start_inside_furniture_moves_to_the_nearest_free_cell() -> None:
    world = HouseWorld(bedroom(BED), BED_CENTRE)

    here = Point2D(world.pose().x, world.pose().y)
    assert distance_to_footprint(here, BED.footprint) >= CAR_CLEARANCE_M


def test_the_lidar_stops_at_furniture_and_never_maps_it_as_floor() -> None:
    world = MappingWorld(bedroom(BED), START)

    behind_the_bed = world.grid.cell_of(Point2D(3.0, 3.75))
    assert behind_the_bed not in world.map.cells
    assert not world.map.cells.keys() & world.grid.blocked_cells()


def test_a_drive_to_the_bed_in_an_unknown_home_stops_beside_it() -> None:
    world = MappingWorld(bedroom(BED), START)

    result = world.go_to(Pose2D(BED_CENTRE.x, BED_CENTRE.y), timeout_s=120.0)

    assert result.status is NavStatus.ARRIVED
    here = Point2D(result.final_pose.x, result.final_pose.y)
    assert CAR_CLEARANCE_M <= distance_to_footprint(here, BED.footprint) <= 0.5
    assert all(distance_to_footprint(point, BED.footprint) > 0 for point in world.trail)


def test_the_map_closes_around_the_bed_once_the_car_has_driven_round_it() -> None:
    world = MappingWorld(House(rooms=(ROOM,), openings=(), items=(BED,)), START)

    for corner in (Point2D(5.4, 0.6), OPPOSITE, Point2D(0.6, 3.4), START):
        world.go_to(Pose2D(corner.x, corner.y), timeout_s=120.0)

    assert world.known_map().frontiers == ()


def test_a_gap_narrower_than_the_car_needs_is_closed() -> None:
    wardrobe = Item(
        "Dresser|1",
        "Dresser",
        Point2D(6.0 - 0.3 - WALL_GAP_M, 2.0),
        0.4,
        "bedroom",
        footprint=box_footprint(Point2D(6.0 - 0.3 - WALL_GAP_M, 2.0), (0.6, 0.8, 3.6), 0.0),
    )

    grid = NavGrid(bedroom(wardrobe))

    assert grid.path(START, Point2D(7.5, 2.0)) is None
