import math

from car_core import Detection, House, Metres, NavResult, NavStatus, Point2D, Pose2D

from car_sim.nav_grid import NavGrid
from car_sim.sight import visible_items
from car_sim.world import SimClock

DEFAULT_SPEED_MPS = 0.3
DEFAULT_TURN_RATE_RADPS = 1.0
DEFAULT_SIGHT_RANGE: Metres = 1.5


class HouseWorld:
    def __init__(
        self,
        house: House,
        start: Point2D,
        *,
        speed_mps: float = DEFAULT_SPEED_MPS,
        turn_rate_radps: float = DEFAULT_TURN_RATE_RADPS,
        sight_range: Metres = DEFAULT_SIGHT_RANGE,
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
        self._grid = NavGrid(house)
        start_cell = self._grid.snap_to_cell(start)
        if start_cell is None:
            msg = f"The start ({start.x}, {start.y}) is not on the floor of the house."
            raise ValueError(msg)
        self._position = self._grid.centre(start_cell)
        self._yaw = 0.0
        self._speed_mps = speed_mps
        self._look_duration_s = 2 * math.pi / turn_rate_radps
        self._sight_range = sight_range
        self.clock = SimClock()
        self.distance_driven: Metres = 0.0
        self.trail: list[Point2D] = [self._position]
        self.look_steps: list[int] = []

    def pose(self) -> Pose2D:
        return Pose2D(self._position.x, self._position.y, self._yaw)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        if timeout_s <= 0:
            msg = f"Timeout must be greater than 0, got {timeout_s} s."
            raise ValueError(msg)
        path = self._grid.path(self._position, Point2D(goal.x, goal.y))
        if path is None:
            return NavResult(NavStatus.BLOCKED, self.pose(), 0.0)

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
        self._yaw = goal.yaw
        self._finish_drive(driven, duration_s)
        return NavResult(NavStatus.ARRIVED, self.pose(), duration_s)

    def look_around(self) -> tuple[Detection, ...]:
        self.clock.advance(self._look_duration_s)
        self.look_steps.append(len(self.trail) - 1)
        return tuple(
            Detection(item.kind, item.position)
            for item in visible_items(self._house, self._position, self._sight_range)
        )

    def _finish_drive(self, driven: Metres, duration_s: float) -> None:
        self.distance_driven += driven
        self.clock.advance(duration_s)
