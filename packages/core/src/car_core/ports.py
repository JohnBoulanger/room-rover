from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from car_core.geometry import Pose2D, Seconds


class NavStatus(StrEnum):
    ARRIVED = "arrived"
    BLOCKED = "blocked"
    TIMED_OUT = "timed_out"


@dataclass(frozen=True, slots=True)
class NavResult:
    status: NavStatus
    final_pose: Pose2D
    duration_s: float


class Clock(Protocol):
    def now(self) -> Seconds: ...


class Navigator(Protocol):
    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult: ...


class Localizer(Protocol):
    def pose(self) -> Pose2D: ...


class Speaker(Protocol):
    def say(self, text: str) -> None: ...
