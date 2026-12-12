"""In a ProcTHOR house record, the two numbers of a door hole are distances along `wall0`, from the
first floor corner in the polygon of that wall. Decision 0018 has the measurement.
"""

import gzip
import json
from collections import defaultdict
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import NotRequired, TextIO, TypedDict, cast

from car_core import House, Item, Opening, Point2D, Room

from car_sim.footprints import footprint_of

SEGMENT_KEY_DECIMALS = 3


class RawPoint(TypedDict):
    x: float
    y: float
    z: float


class RawRoom(TypedDict):
    id: str
    roomType: str
    floorPolygon: list[RawPoint]


class RawWall(TypedDict):
    id: str
    roomId: str
    polygon: list[RawPoint]
    empty: NotRequired[bool]


class RawDoor(TypedDict):
    id: str
    room0: str
    room1: str
    wall0: str
    holePolygon: list[RawPoint]


class RawChild(TypedDict):
    id: str
    position: RawPoint


class RawObject(TypedDict):
    id: str
    position: RawPoint
    assetId: NotRequired[str]
    rotation: NotRequired[RawPoint]
    children: NotRequired[list[RawChild]]


class RawHouse(TypedDict):
    rooms: list[RawRoom]
    walls: list[RawWall]
    doors: list[RawDoor]
    objects: list[RawObject]


type SegmentKey = frozenset[tuple[float, float]]


def _floor_point(raw: RawPoint) -> Point2D:
    return Point2D(raw["x"], raw["z"])


def _kind(object_id: str) -> str:
    return object_id.split("|", maxsplit=1)[0]


def _floor_corners(wall: RawWall) -> tuple[Point2D, Point2D]:
    first, second = (_floor_point(corner) for corner in wall["polygon"] if corner["y"] == 0)
    return first, second


def _point_along(start: Point2D, end: Point2D, distance: float) -> Point2D:
    fraction = min(1.0, max(0.0, distance / start.distance_to(end)))
    return Point2D(start.x + (end.x - start.x) * fraction, start.y + (end.y - start.y) * fraction)


def _segment_key(start: Point2D, end: Point2D) -> SegmentKey:
    return frozenset(
        (round(corner.x, SEGMENT_KEY_DECIMALS), round(corner.y, SEGMENT_KEY_DECIMALS))
        for corner in (start, end)
    )


def _door_openings(doors: Sequence[RawDoor], walls: Sequence[RawWall]) -> Iterator[Opening]:
    wall_by_id = {wall["id"]: wall for wall in walls}
    for door in doors:
        if door["room0"] == door["room1"]:
            continue
        start, end = _floor_corners(wall_by_id[door["wall0"]])
        distances = sorted(corner["x"] for corner in door["holePolygon"])
        yield Opening(
            room_a=door["room0"],
            room_b=door["room1"],
            start=_point_along(start, end, distances[0]),
            end=_point_along(start, end, distances[-1]),
        )


def _open_wall_openings(walls: Sequence[RawWall]) -> Iterator[Opening]:
    walls_by_segment: defaultdict[SegmentKey, list[RawWall]] = defaultdict(list)
    for wall in walls:
        walls_by_segment[_segment_key(*_floor_corners(wall))].append(wall)

    done: set[tuple[SegmentKey, frozenset[str]]] = set()
    for wall in walls:
        if not wall.get("empty", False):
            continue
        start, end = _floor_corners(wall)
        segment = _segment_key(start, end)
        for other in walls_by_segment[segment]:
            rooms = frozenset((wall["roomId"], other["roomId"]))
            is_other_side = other["roomId"] != wall["roomId"] and other.get("empty", False)
            if not is_other_side or (segment, rooms) in done:
                continue
            done.add((segment, rooms))
            yield Opening(room_a=wall["roomId"], room_b=other["roomId"], start=start, end=end)


def _items(objects: Sequence[RawObject], rooms: Sequence[Room]) -> Iterator[Item]:
    for raw in objects:
        position = _floor_point(raw["position"])
        room = next((room for room in rooms if room.contains(position)), None)
        if room is None:
            msg = f"The object {raw['id']!r} is outside every room."
            raise ValueError(msg)
        asset_id = raw.get("assetId")
        turn = raw.get("rotation", {"x": 0.0, "y": 0.0, "z": 0.0})["y"]
        yield Item(
            id=raw["id"],
            kind=_kind(raw["id"]),
            position=position,
            height=raw["position"]["y"],
            room_id=room.id,
            footprint=()
            if asset_id is None
            else footprint_of(asset_id, position, raw["position"]["y"], turn),
        )
        for child in raw.get("children", []):
            yield Item(
                id=child["id"],
                kind=_kind(child["id"]),
                position=_floor_point(child["position"]),
                height=child["position"]["y"],
                room_id=room.id,
                holder_id=raw["id"],
            )


def load_house(record: RawHouse) -> House:
    rooms = tuple(
        Room(
            id=raw["id"],
            kind=raw["roomType"],
            outline=tuple(_floor_point(corner) for corner in raw["floorPolygon"]),
        )
        for raw in record["rooms"]
    )
    openings = (
        *_door_openings(record["doors"], record["walls"]),
        *_open_wall_openings(record["walls"]),
    )
    return House(rooms=rooms, openings=openings, items=tuple(_items(record["objects"], rooms)))


def _open_text(path: Path) -> TextIO:
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open(encoding="utf-8")


def read_houses(path: Path) -> Iterator[House]:
    with _open_text(path) as lines:
        for line in lines:
            yield load_house(cast("RawHouse", json.loads(line)))
