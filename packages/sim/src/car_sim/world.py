"""The fake world is simple on purpose. The car moves in a straight line at a constant speed, and
there are no walls. A test that passes there proves agent logic. It does not prove that the car
can drive.
"""

import math
from dataclasses import dataclass, field

from car_core import NavResult, NavStatus, Pose2D


class SimClock:
    def __init__(self) -> None:
        self._now = 0.0

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            msg = f"Cannot move the clock back: {seconds} s."
            raise ValueError(msg)
        self._now += seconds


@dataclass
class FakeWorld:
    pose: Pose2D
    speed_mps: float = 0.3
    clock: SimClock = field(default_factory=SimClock)
    spoken: list[str] = field(default_factory=list[str])
    _blocked_goals: set[Pose2D] = field(default_factory=set[Pose2D], init=False, repr=False)

    def __post_init__(self) -> None:
        if self.speed_mps <= 0:
            msg = f"Speed must be greater than 0, got {self.speed_mps} m/s."
            raise ValueError(msg)

    def block(self, goal: Pose2D) -> None:
        self._blocked_goals.add(goal)

    def unblock(self, goal: Pose2D) -> None:
        self._blocked_goals.discard(goal)

    def is_blocked(self, goal: Pose2D) -> bool:
        return goal in self._blocked_goals


class SimNavigator:
    def __init__(self, world: FakeWorld) -> None:
        self._world = world

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        if timeout_s <= 0:
            msg = f"Timeout must be greater than 0, got {timeout_s} s."
            raise ValueError(msg)

        world = self._world
        if world.is_blocked(goal):
            return NavResult(NavStatus.BLOCKED, world.pose, 0.0)

        start = world.pose
        distance = start.distance_to(goal)
        travel_time = distance / world.speed_mps
        if travel_time <= timeout_s:
            world.pose = goal
            world.clock.advance(travel_time)
            return NavResult(NavStatus.ARRIVED, goal, travel_time)

        fraction = (world.speed_mps * timeout_s) / distance
        heading = math.atan2(goal.y - start.y, goal.x - start.x)
        world.pose = Pose2D(
            x=start.x + (goal.x - start.x) * fraction,
            y=start.y + (goal.y - start.y) * fraction,
            yaw=heading,
        )
        world.clock.advance(timeout_s)
        return NavResult(NavStatus.TIMED_OUT, world.pose, timeout_s)


class SimLocalizer:
    def __init__(self, world: FakeWorld) -> None:
        self._world = world

    def pose(self) -> Pose2D:
        return self._world.pose


class SimSpeaker:
    def __init__(self, world: FakeWorld) -> None:
        self._world = world

    def say(self, text: str) -> None:
        self._world.spoken.append(text)
