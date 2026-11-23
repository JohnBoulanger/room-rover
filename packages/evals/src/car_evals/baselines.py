import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from car_core import House, Item, Localizer, Metres, Navigator, Observer, Point2D, Pose2D
from car_sim import NavGrid

from car_evals.grader import Report
from car_evals.tasks import nearest_viewpoint

NAV_TIMEOUT_S = 600.0
NOT_FOUND = Report(found_at=None)


class Car(Navigator, Localizer, Observer, Protocol):
    pass


@dataclass(frozen=True, slots=True)
class HomeMap:
    house: House
    grid: NavGrid


type Searcher = Callable[[Car, HomeMap, str, random.Random], Report]


def _position(car: Car) -> Point2D:
    pose = car.pose()
    return Point2D(pose.x, pose.y)


def _path_length(car: Car, home: HomeMap, place: Item) -> Metres:
    length = home.grid.path_length(_position(car), place.position)
    return math.inf if length is None else length


def _look_for(car: Car, target_kind: str) -> Report:
    for detection in car.look_around():
        if detection.kind == target_kind:
            return Report(found_at=detection.position)
    return NOT_FOUND


def _furniture_by_room(car: Car, home: HomeMap) -> dict[str, list[Item]]:
    rooms: dict[str, list[Item]] = {}
    for place in home.house.items:
        if _path_length(car, home, place) < math.inf:
            rooms.setdefault(place.room_id, []).append(place)
    return rooms


def _search_room(car: Car, home: HomeMap, furniture: Sequence[Item], target_kind: str) -> Report:
    not_searched = list(furniture)
    while not_searched:
        place = min(not_searched, key=lambda place: _path_length(car, home, place))
        not_searched.remove(place)
        car.go_to(Pose2D(place.position.x, place.position.y), timeout_s=NAV_TIMEOUT_S)
        report = _look_for(car, target_kind)
        if report.found_at is not None:
            return report
    return NOT_FOUND


def random_room_order(car: Car, home: HomeMap, target_kind: str, rng: random.Random) -> Report:
    rooms = _furniture_by_room(car, home)
    order = sorted(rooms)
    rng.shuffle(order)
    for room_id in order:
        report = _search_room(car, home, rooms[room_id], target_kind)
        if report.found_at is not None:
            return report
    return NOT_FOUND


def nearest_room_first(car: Car, home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
    rooms = _furniture_by_room(car, home)
    while rooms:
        nearest_room = min(
            rooms,
            key=lambda room_id: min(_path_length(car, home, place) for place in rooms[room_id]),
        )
        report = _search_room(car, home, rooms.pop(nearest_room), target_kind)
        if report.found_at is not None:
            return report
    return NOT_FOUND


def perfect(car: Car, home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
    viewpoint = nearest_viewpoint(home.house, home.grid, _position(car), target_kind)
    if viewpoint is None:
        return NOT_FOUND
    car.go_to(Pose2D(viewpoint.position.x, viewpoint.position.y), timeout_s=NAV_TIMEOUT_S)
    return _look_for(car, target_kind)
