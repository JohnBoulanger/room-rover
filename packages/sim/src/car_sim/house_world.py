"""The car in a `HouseWorld` always stands at the centre of a grid cell. A start point and a goal
point snap to the nearest free cell. A goal on a blocked cell gives a stop at the reachable free
cell of its room nearest to the goal (`NavGrid.stop_cell`), and on arrival the car faces the
goal. Otherwise, on arrival, the car takes the yaw of the goal. After a timeout, the car stands
at the last cell that it reached in time, its yaw points along its last step, and the clock has
advanced by the full timeout.

`HouseWorld.look_steps` holds one number for each look: the index in `trail` of the cell where
the car stood.
"""

import math
import random
from collections import Counter
from itertools import accumulate, pairwise

from car_core import (
    FURNITURE_KINDS,
    Detection,
    House,
    Item,
    Metres,
    NavResult,
    NavStatus,
    Point2D,
    Pose2D,
)

from car_sim.faults import PHANTOM_CLEARANCE_M, Fault, Faults
from car_sim.nav_grid import grid_of
from car_sim.sight import visible_items
from car_sim.world import SimClock

DEFAULT_SPEED_MPS = 0.3
DEFAULT_TURN_RATE_RADPS = 1.0
DEFAULT_SIGHT_RANGE: Metres = 1.5


def _first_half(path: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
    driven = list(accumulate(a.distance_to(b) for a, b in pairwise(path)))
    return path[: 1 + sum(length <= driven[-1] / 2 for length in driven)]


class HouseWorld:
    def __init__(  # noqa: PLR0913
        self,
        house: House,
        start: Point2D,
        *,
        speed_mps: float = DEFAULT_SPEED_MPS,
        turn_rate_radps: float = DEFAULT_TURN_RATE_RADPS,
        sight_range: Metres = DEFAULT_SIGHT_RANGE,
        faults: Faults | None = None,
    ) -> None:
        for name, value in (
            ("speed", speed_mps),
            ("turn rate", turn_rate_radps),
            ("sight range", sight_range),
        ):
            if value <= 0:
                msg = f"The {name} must be greater than 0, got {value}."
                raise ValueError(msg)
        self._house = house
        self._grid = grid_of(house)
        start_cell = self._grid.snap_to_cell(start)
        if start_cell is None:
            msg = f"The start ({start.x}, {start.y}) is not on the floor of the house."
            raise ValueError(msg)
        self._position = self._grid.centre(start_cell)
        self._yaw = 0.0
        self._speed_mps = speed_mps
        self._look_duration_s = 2 * math.pi / turn_rate_radps
        self._sight_range = sight_range
        self._faults = faults
        self._rng = random.Random("" if faults is None else faults.seed)
        self._blocked_goals: set[Point2D] = set()
        self.clock = SimClock()
        self.distance_driven: Metres = 0.0
        self.trail: list[Point2D] = [self._position]
        self.look_steps: list[int] = []
        self.faults_met: Counter[Fault] = Counter()

    def pose(self) -> Pose2D:
        return Pose2D(self._position.x, self._position.y, self._yaw)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        if timeout_s <= 0:
            msg = f"Timeout must be greater than 0, got {timeout_s} s."
            raise ValueError(msg)
        goal_point = Point2D(goal.x, goal.y)
        path = self._grid.path(self._position, goal_point)
        if path is None:
            return NavResult(NavStatus.BLOCKED, self.pose(), 0.0)

        status = NavStatus.ARRIVED
        if self._faults is not None and len(path) > 1:
            is_a_second_try = goal_point in self._blocked_goals
            self._blocked_goals.discard(goal_point)
            if not is_a_second_try and self._happens(Fault.BLOCKED, self._faults.p_block):
                self._blocked_goals.add(goal_point)
                return NavResult(NavStatus.BLOCKED, self.pose(), 0.0)
            if self._happens(Fault.TIMED_OUT, self._faults.p_timeout):
                path = _first_half(path)
                status = NavStatus.TIMED_OUT

        driven = 0.0
        for point in path[1:]:
            step = self._position.distance_to(point)
            if (driven + step) / self._speed_mps > timeout_s:
                self._finish_drive(driven, timeout_s)
                return NavResult(NavStatus.TIMED_OUT, self.pose(), timeout_s)
            self._yaw = math.atan2(point.y - self._position.y, point.x - self._position.x)
            self._position = point
            self.trail.append(point)
            driven += step

        duration_s = driven / self._speed_mps
        if status is NavStatus.ARRIVED:
            self._yaw = self._arrival_yaw(goal)
        self._finish_drive(driven, duration_s)
        return NavResult(status, self.pose(), duration_s)

    def _arrival_yaw(self, goal: Pose2D) -> float:
        target = Point2D(goal.x, goal.y)
        if not self._grid.is_blocked(target) or self._position == target:
            return goal.yaw
        return math.atan2(target.y - self._position.y, target.x - self._position.x)

    def look_around(self) -> tuple[Detection, ...]:
        self.clock.advance(self._look_duration_s)
        self.look_steps.append(len(self.trail) - 1)
        seen = tuple(Detection(item.kind, item.position) for item in self._items_in_view())
        if self._faults is None:
            return seen
        return self._with_wrong_detections(seen, self._faults)

    def _items_in_view(self) -> tuple[Item, ...]:
        return visible_items(self._house, self._position, self._sight_range)

    def _with_wrong_detections(
        self, seen: tuple[Detection, ...], faults: Faults
    ) -> tuple[Detection, ...]:
        kept = tuple(
            thing
            for thing in seen
            if thing.kind != faults.target_kind or not self._happens(Fault.MISSED, faults.p_miss)
        )
        targets = [item.position for item in self._house.items if item.kind == faults.target_kind]
        places = [
            thing
            for thing in kept
            if thing.kind in FURNITURE_KINDS
            and all(thing.position.distance_to(target) > PHANTOM_CLEARANCE_M for target in targets)
        ]
        if places and self._happens(Fault.PHANTOM, faults.p_phantom):
            place = self._rng.choice(places)
            kept = (*kept, Detection(faults.target_kind, place.position))
        return kept

    def _happens(self, fault: Fault, probability: float) -> bool:
        if self._rng.random() >= probability:
            return False
        self.faults_met[fault] += 1
        return True

    def _finish_drive(self, driven: Metres, duration_s: float) -> None:
        self.distance_driven += driven
        self.clock.advance(duration_s)
