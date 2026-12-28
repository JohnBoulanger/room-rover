"""`demo/src/home.json` is the one record of the invented home of the race demo (decision 0047).
The demo app draws it, and this module makes a `House` from it, so the real agent searches the
same rooms, doors, and furniture that a visitor drives through. Positions are in metres: x grows
to the right and y grows down on the map of the app. A `box` is [left, top, right, bottom].

`mirrored()` is the same home with y growing up. The agent searches that one, because a model takes
a larger y as north, and north is the top of the map of the app.

`fingerprint` changes with each change of `home.json`. A recorded run keeps it, so a test can tell
that the home changed after the recording.

The dog sits on the floor with no holder. So a look returns it from anywhere in its room, and from
up to 6 m through an open door, as it does for furniture. A visitor also sees the dog from across
a room, because the camera of the app is above most furniture.

`anywhere()` draws the hiding places that are not one of the usual spots. A place is a free cell
with free cells around it, more than 5 m from the start of the visitor, and with a wall between
it and both starts. The rooms take turns, so each room gets about the same number of places.
"""

import json
import random
from collections.abc import Iterator
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Literal, TypedDict

from car_core import House, Item, Metres, Opening, Point2D, Room
from car_sim import grid_of, has_clear_line

from car_evals.dog import DOG_CENTRE_HEIGHT_M, DOG_KIND

FURNITURE_HEIGHT_M: Metres = 0.45
MIN_START_DISTANCE_M: Metres = 5.0
MIN_PLACE_DISTANCE_M: Metres = 1.5

KIND_NAMES = {
    "bed": ("Bed", "bed"),
    "bin": ("GarbageCan", "bin"),
    "bookcase": ("Bookcase", "bookcase"),
    "box": ("Box", "box"),
    "chair": ("Chair", "chair"),
    "coffee": ("CoffeeTable", "coffee table"),
    "counter": ("CounterTop", "kitchen counter"),
    "desk": ("Desk", "desk"),
    "dogbed": ("DogBed", "dog bed"),
    "dresser": ("Dresser", "dresser"),
    "drums": ("DrumKit", "drums"),
    "fridge": ("Fridge", "fridge"),
    "island": ("CounterTop", "kitchen island"),
    "lamp": ("FloorLamp", "floor lamp"),
    "piano": ("Piano", "piano"),
    "plant": ("HousePlant", "plant"),
    "shelf": ("ShelvingUnit", "shelf"),
    "sink": ("Sink", "sink"),
    "sofa": ("Sofa", "sofa"),
    "stool": ("Stool", "stool"),
    "table": ("DiningTable", "table"),
    "toilet": ("Toilet", "toilet"),
    "tub": ("Bathtub", "bath tub"),
    "tv": ("TVStand", "TV"),
    "wardrobe": ("Wardrobe", "wardrobe"),
    "washer": ("WashingMachine", "washing machine"),
}


class RoomRecord(TypedDict):
    id: str
    name: str
    kind: str
    box: tuple[float, float, float, float]


DoorRecord = TypedDict(
    "DoorRecord",
    {"between": tuple[str, str], "from": tuple[float, float], "to": tuple[float, float]},
)


class FurnitureRecord(TypedDict):
    kind: str
    x: float
    y: float
    w: float
    d: float
    back: Literal["n", "e", "s", "w"]


class SpotRecord(TypedDict):
    id: str
    at: tuple[float, float]
    label: str


class HomeRecord(TypedDict):
    size: tuple[float, float]
    claude_start: tuple[float, float]
    player_start: tuple[float, float]
    rooms: list[RoomRecord]
    walls: list[tuple[float, float, float, float]]
    doors: list[DoorRecord]
    furniture: list[FurnitureRecord]
    hiding_spots: list[SpotRecord]


@dataclass(frozen=True, slots=True)
class HidingPlace:
    id: str
    position: Point2D
    label: str


@dataclass(frozen=True, slots=True)
class DemoHome:
    house: House
    size: tuple[Metres, Metres]
    claude_start: Point2D
    player_start: Point2D
    room_names: dict[str, str]
    item_names: dict[str, str]
    usual_spots: tuple[HidingPlace, ...]
    fingerprint: str


def _box_corners(
    left: Metres, top: Metres, right: Metres, bottom: Metres
) -> tuple[Point2D, Point2D, Point2D, Point2D]:
    return (
        Point2D(left, top),
        Point2D(right, top),
        Point2D(right, bottom),
        Point2D(left, bottom),
    )


def _furniture_item(number: int, record: FurnitureRecord, rooms: tuple[Room, ...]) -> Item:
    centre = Point2D(record["x"], record["y"])
    half_w, half_d = record["w"] / 2, record["d"] / 2
    return Item(
        id=f"{record['kind']}_{number}",
        kind=KIND_NAMES[record["kind"]][0],
        position=centre,
        height=FURNITURE_HEIGHT_M,
        room_id=next(room.id for room in rooms if room.contains(centre)),
        footprint=_box_corners(
            centre.x - half_w, centre.y - half_d, centre.x + half_w, centre.y + half_d
        ),
    )


def read_demo_home(path: Path) -> DemoHome:
    record: HomeRecord = json.loads(path.read_text(encoding="utf-8"))
    rooms = tuple(
        Room(room["id"], room["kind"], _box_corners(*room["box"])) for room in record["rooms"]
    )
    openings = tuple(
        Opening(*door["between"], Point2D(*door["from"]), Point2D(*door["to"]))
        for door in record["doors"]
    )
    items = tuple(
        _furniture_item(number, furniture, rooms)
        for number, furniture in enumerate(record["furniture"])
    )
    return DemoHome(
        house=House(rooms, openings, items),
        size=record["size"],
        claude_start=Point2D(*record["claude_start"]),
        player_start=Point2D(*record["player_start"]),
        room_names={room["id"]: room["name"] for room in record["rooms"]},
        item_names={
            item.id: KIND_NAMES[furniture["kind"]][1]
            for item, furniture in zip(items, record["furniture"], strict=True)
        },
        usual_spots=tuple(
            HidingPlace(spot["id"], Point2D(*spot["at"]), spot["label"])
            for spot in record["hiding_spots"]
        ),
        fingerprint=sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:12],
    )


def mirrored_point(home: DemoHome, point: Point2D) -> Point2D:
    return Point2D(point.x, home.size[1] - point.y)


def mirrored(home: DemoHome, house: House) -> House:
    def flip(point: Point2D) -> Point2D:
        return mirrored_point(home, point)

    return House(
        tuple(
            replace(room, outline=tuple(flip(corner) for corner in room.outline))
            for room in house.rooms
        ),
        tuple(
            replace(opening, start=flip(opening.start), end=flip(opening.end))
            for opening in house.openings
        ),
        tuple(
            replace(
                item,
                position=flip(item.position),
                footprint=tuple(flip(corner) for corner in item.footprint),
            )
            for item in house.items
        ),
    )


def _nearest_item(house: House, room_id: str, point: Point2D) -> Item:
    return min(
        (item for item in house.items if item.room_id == room_id),
        key=lambda item: (item.position.distance_to(point), item.id),
    )


def with_dog(home: DemoHome, place: HidingPlace) -> House:
    house = home.house
    room = house.room_at(place.position)
    if room is None:
        msg = f"The hiding place {place.id!r} is outside the home."
        raise ValueError(msg)
    dog = Item(
        id=f"{DOG_KIND}|{place.id}",
        kind=DOG_KIND,
        position=place.position,
        height=DOG_CENTRE_HEIGHT_M,
        room_id=room.id,
    )
    return House(house.rooms, house.openings, (*house.items, dog))


def _open_floor(home: DemoHome) -> dict[str, list[Point2D]]:
    grid = grid_of(home.house)
    around = [(column, row) for column in (-1, 0, 1) for row in (-1, 0, 1)]
    open_floor: dict[str, list[Point2D]] = {room.id: [] for room in home.house.rooms}
    for point in grid.centres():
        column, row = grid.cell_of(point)
        room_id = grid.room_of((column, row))
        if (
            room_id is not None
            and all(grid.room_of((column + dx, row + dy)) == room_id for dx, dy in around)
            and point.distance_to(home.player_start) > MIN_START_DISTANCE_M
            and not any(
                has_clear_line(home.house, start, point)
                for start in (home.claude_start, home.player_start)
            )
        ):
            open_floor[room_id].append(point)
    return open_floor


def anywhere(home: DemoHome, seed: int) -> Iterator[HidingPlace]:
    rng = random.Random(seed)
    open_floor = _open_floor(home)
    taken = [spot.position for spot in home.usual_spots]
    number = 0
    while True:
        rooms = [room_id for room_id, points in open_floor.items() if points]
        if not rooms:
            return
        rng.shuffle(rooms)
        for room_id in rooms:
            free = [
                point
                for point in open_floor[room_id]
                if all(point.distance_to(other) >= MIN_PLACE_DISTANCE_M for other in taken)
            ]
            open_floor[room_id] = free
            if not free:
                continue
            point = rng.choice(free)
            taken.append(point)
            number += 1
            item = home.item_names[_nearest_item(home.house, room_id, point).id]
            room_name = home.room_names[room_id].lower()
            yield HidingPlace(f"anywhere-{number:02}", point, f"Near the {item} in the {room_name}")
