"""`demo/src/home.json` is the one record of the invented home of the race demo (decision 0047).
The demo app draws it, and this module makes a `House` from it, so the real agent searches the
same rooms, doors, and furniture that a visitor drives through. Positions are in metres: x grows
to the right and y grows down on the map of the app. A `box` is [left, top, right, bottom].

`mirrored()` is the same home with y growing up. The agent searches that one, because a model takes
a larger y as north, and north is the top of the map of the app.

`fingerprint` changes with each change of `home.json`. A recorded run keeps it, so a test can tell
that the home changed after the recording.

`DemoWorld` is the simulator of the demo. Furniture hides the dog there, as it does for a visitor.
A look returns the dog from anywhere in its room, and from up to 6 m through an open door, but
only when no piece of furniture is on the line between them. From within 1.5 m, only a wall hides
it. A car looks between the legs of a table, a chair, a stool, and a lamp, so these hide nothing.
"""

import json
import math
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Literal, TypedDict

from car_core import House, Item, Metres, Opening, Point2D, Room
from car_sim import MappingWorld, has_clear_line

from car_evals.dog import DOG_CENTRE_HEIGHT_M, DOG_KIND

FURNITURE_HEIGHT_M: Metres = 0.45
CLOSE_M: Metres = 1.5
SIGHT_STEP_M: Metres = 0.05
OPEN_KINDS = frozenset({"Chair", "CoffeeTable", "DiningTable", "FloorLamp", "Stool"})

KIND_NAMES = {
    "bed": "Bed",
    "bin": "GarbageCan",
    "bookcase": "Bookcase",
    "box": "Box",
    "chair": "Chair",
    "coffee": "CoffeeTable",
    "counter": "CounterTop",
    "desk": "Desk",
    "dogbed": "DogBed",
    "dresser": "Dresser",
    "drums": "DrumKit",
    "fridge": "Fridge",
    "island": "CounterTop",
    "lamp": "FloorLamp",
    "piano": "Piano",
    "plant": "HousePlant",
    "shelf": "ShelvingUnit",
    "sink": "Sink",
    "sofa": "Sofa",
    "stool": "Stool",
    "table": "DiningTable",
    "toilet": "Toilet",
    "tub": "Bathtub",
    "tv": "TVStand",
    "wardrobe": "Wardrobe",
    "washer": "WashingMachine",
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
    hiding_spots: tuple[HidingPlace, ...]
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
        kind=KIND_NAMES[record["kind"]],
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
        hiding_spots=tuple(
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


def _is_on(item: Item, point: Point2D) -> bool:
    xs = [corner.x for corner in item.footprint]
    ys = [corner.y for corner in item.footprint]
    return min(xs) < point.x < max(xs) and min(ys) < point.y < max(ys)


def furniture_hides(house: House, eye: Point2D, target: Point2D) -> bool:
    solid = [item for item in house.items if item.footprint and item.kind not in OPEN_KINDS]
    steps = max(1, math.ceil(eye.distance_to(target) / SIGHT_STEP_M))
    return any(
        _is_on(item, Point2D(eye.x + (target.x - eye.x) * part, eye.y + (target.y - eye.y) * part))
        for part in (step / steps for step in range(1, steps))
        for item in solid
    )


class DemoWorld(MappingWorld):
    def _items_in_view(self) -> tuple[Item, ...]:
        return tuple(
            item
            for item in super()._items_in_view()
            if item.kind != DOG_KIND or self._shows(item.position)
        )

    def _shows(self, dog: Point2D) -> bool:
        eye = self._position
        is_close = eye.distance_to(dog) <= CLOSE_M and has_clear_line(self._house, eye, dog)
        return is_close or not furniture_hides(self._house, eye, dog)
