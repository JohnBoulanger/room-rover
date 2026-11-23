import gzip
from pathlib import Path

import pytest
from car_core import Item, Opening, Point2D
from car_sim import load_house, read_houses
from car_sim.procthor import RawDoor, RawHouse, RawObject, RawPoint, RawRoom, RawWall

SAMPLE_FILE = Path(__file__).parent / "data" / "procthor_sample.jsonl"

type FloorXZ = tuple[float, float]


def corner(x: float, z: float, y: float = 0.0) -> RawPoint:
    return {"x": x, "y": y, "z": z}


def room(room_id: str, kind: str, corners: list[FloorXZ]) -> RawRoom:
    return {"id": room_id, "roomType": kind, "floorPolygon": [corner(x, z) for x, z in corners]}


def wall(
    room_id: str,
    start: FloorXZ,
    end: FloorXZ,
    *,
    is_open: bool = False,
    raised_corners_first: bool = False,
) -> RawWall:
    floor = [corner(*start), corner(*end)]
    raised = [corner(*start, y=3.0), corner(*end, y=3.0)]
    result: RawWall = {
        "id": f"wall|{room_id}|{start}|{end}",
        "roomId": room_id,
        "polygon": raised + floor if raised_corners_first else floor + raised,
    }
    if is_open:
        result["empty"] = True
    return result


def door(in_wall: RawWall, hole_from: float, hole_to: float, *, to_room: str = "room|2") -> RawDoor:
    return {
        "id": "door|1|2",
        "room0": in_wall["roomId"],
        "room1": to_room,
        "wall0": in_wall["id"],
        "holePolygon": [corner(hole_from, 0.0), corner(hole_to, 0.0, y=2.0)],
    }


KITCHEN = room("room|1", "Kitchen", [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)])
LIVING_ROOM = room("room|2", "LivingRoom", [(4.0, 0.0), (8.0, 0.0), (8.0, 4.0), (4.0, 4.0)])
SHARED_WALL = wall("room|1", (4.0, 0.0), (4.0, 4.0))


def house(
    walls: list[RawWall], doors: list[RawDoor] | None = None, objects: list[RawObject] | None = None
) -> RawHouse:
    return {
        "rooms": [KITCHEN, LIVING_ROOM],
        "walls": walls,
        "doors": doors or [],
        "objects": objects or [],
    }


def test_rooms_keep_their_type_and_use_x_and_z_as_floor_coordinates() -> None:
    loaded = load_house(house([SHARED_WALL]))

    assert [(loaded_room.id, loaded_room.kind) for loaded_room in loaded.rooms] == [
        ("room|1", "Kitchen"),
        ("room|2", "LivingRoom"),
    ]
    assert loaded.rooms[1].outline == (
        Point2D(4.0, 0.0),
        Point2D(8.0, 0.0),
        Point2D(8.0, 4.0),
        Point2D(4.0, 4.0),
    )


def test_a_door_becomes_an_opening_at_its_hole_in_the_wall() -> None:
    loaded = load_house(house([SHARED_WALL], [door(SHARED_WALL, 0.5, 1.5)]))

    assert loaded.openings == (Opening("room|1", "room|2", Point2D(4.0, 0.5), Point2D(4.0, 1.5)),)


def test_the_hole_is_measured_from_the_first_floor_corner_of_the_wall() -> None:
    reversed_wall = wall("room|1", (4.0, 4.0), (4.0, 0.0))

    loaded = load_house(house([reversed_wall], [door(reversed_wall, 0.5, 1.5)]))

    assert loaded.openings == (Opening("room|1", "room|2", Point2D(4.0, 3.5), Point2D(4.0, 2.5)),)


def test_a_wall_can_list_its_raised_corners_first() -> None:
    wall_with_raised_corners_first = wall(
        "room|1", (4.0, 0.0), (4.0, 4.0), raised_corners_first=True
    )

    loaded = load_house(
        house([wall_with_raised_corners_first], [door(wall_with_raised_corners_first, 0.5, 1.5)])
    )

    assert loaded.openings == (Opening("room|1", "room|2", Point2D(4.0, 0.5), Point2D(4.0, 1.5)),)


def test_a_door_to_the_outside_is_not_an_opening() -> None:
    loaded = load_house(house([SHARED_WALL], [door(SHARED_WALL, 0.5, 1.5, to_room="room|1")]))

    assert loaded.openings == ()


def test_a_hole_that_runs_past_the_wall_ends_at_the_wall_corner() -> None:
    loaded = load_house(house([SHARED_WALL], [door(SHARED_WALL, 3.5, 4.5)]))

    assert loaded.openings == (Opening("room|1", "room|2", Point2D(4.0, 3.5), Point2D(4.0, 4.0)),)


def test_an_open_wall_between_two_rooms_is_one_opening() -> None:
    kitchen_side = wall("room|1", (4.0, 0.0), (4.0, 4.0), is_open=True)
    living_room_side = wall("room|2", (4.0, 4.0), (4.0, 0.0), is_open=True)

    loaded = load_house(house([kitchen_side, living_room_side]))

    assert loaded.openings == (Opening("room|1", "room|2", Point2D(4.0, 0.0), Point2D(4.0, 4.0)),)


def test_a_wall_is_an_opening_only_when_both_rooms_mark_it_as_open() -> None:
    open_kitchen_side = wall("room|1", (4.0, 0.0), (4.0, 4.0), is_open=True)
    closed_living_room_side = wall("room|2", (4.0, 4.0), (4.0, 0.0))
    open_outer_wall = wall("room|1", (0.0, 0.0), (0.0, 4.0), is_open=True)

    loaded = load_house(house([open_kitchen_side, closed_living_room_side, open_outer_wall]))

    assert loaded.openings == ()


def test_objects_become_items_with_a_height_and_a_child_names_its_holder() -> None:
    sofa: RawObject = {
        "id": "Sofa|2|0",
        "position": corner(7.0, 1.0, y=0.4),
        "children": [{"id": "RemoteControl|2|1", "position": corner(7.1, 1.2, y=0.8)}],
    }
    box: RawObject = {"id": "Box|1|0", "position": corner(1.0, 3.0)}

    loaded = load_house(house([SHARED_WALL], objects=[sofa, box]))

    assert loaded.items == (
        Item("Sofa|2|0", "Sofa", Point2D(7.0, 1.0), 0.4, "room|2"),
        Item("RemoteControl|2|1", "RemoteControl", Point2D(7.1, 1.2), 0.8, "room|2", "Sofa|2|0"),
        Item("Box|1|0", "Box", Point2D(1.0, 3.0), 0.0, "room|1"),
    )


def test_an_object_outside_every_room_is_an_error() -> None:
    lost_box: RawObject = {"id": "Box|9|0", "position": corner(20.0, 20.0)}

    with pytest.raises(ValueError, match="outside every room"):
        load_house(house([SHARED_WALL], objects=[lost_box]))


def test_read_houses_loads_each_line_of_a_house_file() -> None:
    houses = list(read_houses(SAMPLE_FILE))

    assert [len(loaded.rooms) for loaded in houses] == [1, 10, 7]
    assert all(loaded.items for loaded in houses)


def test_read_houses_also_reads_a_compressed_file(tmp_path: Path) -> None:
    compressed = tmp_path / "houses.jsonl.gz"
    with gzip.open(compressed, "wt", encoding="utf-8") as file:
        file.write(SAMPLE_FILE.read_text(encoding="utf-8"))

    assert list(read_houses(compressed)) == list(read_houses(SAMPLE_FILE))
