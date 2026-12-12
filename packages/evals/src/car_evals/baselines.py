"""A searcher is a function that takes the car, a `HomeMap`, the kind of the target, and a random
number generator. It returns a `Report`, which holds one `Detection` or nothing. A report is a
success only when its kind is the kind of the target, its position is within 0.5 m of a target,
and the car looked around from a cell that has that target in view. The `HomeMap` of a baseline
holds only the rooms, the openings, and the furniture. Only an `Entrant` with `knows_every_item`
gets each item.
"""

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from car_core import FURNITURE_KINDS, Car, Detection, House, Metres, Point2D, Pose2D, Sighting
from car_sim import NavGrid

from car_evals.grader import Report
from car_evals.tasks import nearest_viewpoint

NAV_TIMEOUT_S = 600.0
NOT_FOUND = Report(found=None)


@dataclass(frozen=True, slots=True)
class HomeMap:
    house: House
    grid: NavGrid
    memory: tuple[Sighting, ...] = ()


type Searcher = Callable[[Car, HomeMap, str, random.Random], Report]


def _position(car: Car) -> Point2D:
    pose = car.pose()
    return Point2D(pose.x, pose.y)


def _path_length(car: Car, home: HomeMap, place: Point2D) -> Metres:
    length = home.grid.path_length(_position(car), place)
    return math.inf if length is None else length


def _target_in(seen: Sequence[Detection], target_kind: str) -> Report:
    return next((Report(found=thing) for thing in seen if thing.kind == target_kind), NOT_FOUND)


def _drive_and_look(car: Car, place: Point2D) -> tuple[Detection, ...]:
    car.go_to(Pose2D(place.x, place.y), timeout_s=NAV_TIMEOUT_S)
    return car.look_around()


def _places_by_room(car: Car, home: HomeMap) -> dict[str, list[Point2D]]:
    if home.house.items:
        places = [(item.room_id, item.position) for item in home.house.items]
    else:
        places = [(room.id, room.inside_point()) for room in home.house.rooms]
    rooms: dict[str, list[Point2D]] = {}
    for room_id, place in places:
        if _path_length(car, home, place) < math.inf:
            rooms.setdefault(room_id, []).append(place)
    return rooms


def _search_places(car: Car, home: HomeMap, places: Sequence[Point2D], target_kind: str) -> Report:
    not_searched = list(places)
    while not_searched:
        place = min(not_searched, key=lambda place: _path_length(car, home, place))
        not_searched.remove(place)
        report = _target_in(_drive_and_look(car, place), target_kind)
        if report.found is not None:
            return report
    return NOT_FOUND


def _search_room(car: Car, home: HomeMap, places: Sequence[Point2D], target_kind: str) -> Report:
    if home.house.items:
        return _search_places(car, home, places, target_kind)
    (room_point,) = places
    seen = _drive_and_look(car, room_point)
    report = _target_in(seen, target_kind)
    if report.found is not None:
        return report
    room = home.house.room_at(room_point)
    furniture = [
        thing.position
        for thing in seen
        if thing.kind in FURNITURE_KINDS and home.house.room_at(thing.position) == room
    ]
    return _search_places(car, home, furniture, target_kind)


def random_room_order(car: Car, home: HomeMap, target_kind: str, rng: random.Random) -> Report:
    rooms = _places_by_room(car, home)
    order = sorted(rooms)
    rng.shuffle(order)
    for room_id in order:
        report = _search_room(car, home, rooms[room_id], target_kind)
        if report.found is not None:
            return report
    return NOT_FOUND


def nearest_room_first(car: Car, home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
    rooms = _places_by_room(car, home)
    while rooms:
        nearest_room = min(
            rooms,
            key=lambda room_id: min(_path_length(car, home, place) for place in rooms[room_id]),
        )
        report = _search_room(car, home, rooms.pop(nearest_room), target_kind)
        if report.found is not None:
            return report
    return NOT_FOUND


def perfect(car: Car, home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
    viewpoint = nearest_viewpoint(home.house, home.grid, _position(car), target_kind)
    if viewpoint is None:
        return NOT_FOUND
    return _target_in(_drive_and_look(car, viewpoint.position), target_kind)
