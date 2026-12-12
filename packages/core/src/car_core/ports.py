"""Only the difference between two `Clock.now()` values has meaning. The zero point is not defined.

`Navigator.go_to` blocks until the car stops. It returns after the car arrived, was blocked, or
ran out of time.

A `Detection` holds only what the real car can know: a kind and a position in the map frame. It
has no item id.

`Observer.look_around` blocks while the car turns one full circle.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from car_core.geometry import Point2D, Pose2D, Seconds


class NavStatus(StrEnum):
    ARRIVED = "arrived"
    BLOCKED = "blocked"
    TIMED_OUT = "timed_out"


@dataclass(frozen=True, slots=True)
class NavResult:
    status: NavStatus
    final_pose: Pose2D
    duration_s: float


@dataclass(frozen=True, slots=True)
class Detection:
    kind: str
    position: Point2D


@dataclass(frozen=True, slots=True)
class Sighting:
    kind: str
    position: Point2D


class Clock(Protocol):
    def now(self) -> Seconds: ...


class Navigator(Protocol):
    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult: ...


class Localizer(Protocol):
    def pose(self) -> Pose2D: ...


class Observer(Protocol):
    def look_around(self) -> tuple[Detection, ...]: ...


class Speaker(Protocol):
    def say(self, text: str) -> None: ...


@dataclass(frozen=True, slots=True)
class Area:
    id: str
    point: Point2D


@dataclass(frozen=True, slots=True)
class Frontier:
    position: Point2D
    width_m: float
    area_id: str


@dataclass(frozen=True, slots=True)
class KnownMap:
    areas: tuple[Area, ...]
    frontiers: tuple[Frontier, ...]


class Mapper(Protocol):
    def known_map(self) -> KnownMap: ...

    def area_at(self, point: Point2D) -> str | None: ...


class Car(Navigator, Localizer, Observer, Protocol):
    pass


class ExplorerCar(Car, Mapper, Protocol):
    pass
