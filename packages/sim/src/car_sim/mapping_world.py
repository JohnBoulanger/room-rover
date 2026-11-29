import math
from collections.abc import Iterable, Mapping, Sequence
from statistics import fmean

from car_core import (
    Area,
    Detection,
    Frontier,
    House,
    KnownMap,
    Metres,
    NavResult,
    NavStatus,
    Point2D,
    Pose2D,
)

from car_sim.house_world import HouseWorld
from car_sim.nav_grid import Cell, NavGrid
from car_sim.sight import is_in_sight_through_a_door

SCAN_RANGE_M: Metres = 6.0
RAYS = 360
SCAN_EVERY_M: Metres = 0.5
MIN_FRONTIER_CELLS = 2
STRAIGHT: tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
AROUND: tuple[Cell, ...] = (*STRAIGHT, (1, 1), (1, -1), (-1, 1), (-1, -1))


def _next_to(cell: Cell, step: Cell) -> Cell:
    return (cell[0] + step[0], cell[1] + step[1])


def scan(grid: NavGrid, eye: Point2D, scan_range: Metres = SCAN_RANGE_M) -> set[Cell]:
    start = grid.cell_of(eye)
    seen = {start}
    ray_step = grid.cell_size / 2
    for ray in range(RAYS):
        angle = 2 * math.pi * ray / RAYS
        cell = start
        for step in range(1, math.floor(scan_range / ray_step) + 1):
            reach = step * ray_step
            there = grid.cell_of(
                Point2D(eye.x + reach * math.cos(angle), eye.y + reach * math.sin(angle))
            )
            if there == cell:
                continue
            passage = grid.passage(cell, there)
            if passage is None:
                break
            seen.update(passage)
            cell = there
    return seen


def frontier_groups(grid: NavGrid, seen: Iterable[Cell]) -> list[list[Cell]]:
    known = set(seen)
    edge = {
        cell
        for cell in known
        if any(
            _next_to(cell, step) not in known and grid.can_pass(cell, _next_to(cell, step))
            for step in STRAIGHT
        )
    }
    groups: list[list[Cell]] = []
    for first in sorted(edge):
        if first not in edge:
            continue
        edge.remove(first)
        group: list[Cell] = []
        queue = [first]
        while queue:
            cell = queue.pop()
            group.append(cell)
            for step in AROUND:
                neighbour = _next_to(cell, step)
                if neighbour in edge:
                    edge.remove(neighbour)
                    queue.append(neighbour)
        if len(group) >= MIN_FRONTIER_CELLS:
            groups.append(sorted(group))
    return groups


class SeenMap:
    def __init__(self, house: House, grid: NavGrid) -> None:
        self._house = house
        self._grid = grid
        self._seen: dict[Cell, str] = {}
        self._areas: dict[str, str] = {}

    @property
    def cells(self) -> Mapping[Cell, str]:
        return self._seen

    def add(self, cells: Iterable[Cell]) -> None:
        for cell in cells:
            room = self._grid.room_of(cell)
            if room is not None and cell not in self._seen:
                self._seen[cell] = self._areas.setdefault(room, f"area_{len(self._areas) + 1}")

    def area_of_room(self, room_id: str) -> str | None:
        return self._areas.get(room_id)

    def room_of_area(self, area_id: str) -> str | None:
        return next((room for room, area in self._areas.items() if area == area_id), None)

    def known_map(self) -> KnownMap:
        areas = tuple(
            Area(area_id, self._area_point(room_id)) for room_id, area_id in self._areas.items()
        )
        frontiers = tuple(
            self._frontier(group) for group in frontier_groups(self._grid, self._seen)
        )
        return KnownMap(areas, frontiers)

    def _area_point(self, room_id: str) -> Point2D:
        room = next(room for room in self._house.rooms if room.id == room_id)
        middle = room.inside_point()
        area = self._areas[room_id]
        cells = [cell for cell, cell_area in self._seen.items() if cell_area == area]
        return self._grid.centre(
            min(cells, key=lambda cell: (self._grid.centre(cell).distance_to(middle), cell))
        )

    def _frontier(self, group: Sequence[Cell]) -> Frontier:
        centres = [self._grid.centre(cell) for cell in group]
        middle = Point2D(fmean(point.x for point in centres), fmean(point.y for point in centres))
        cell = min(group, key=lambda cell: (self._grid.centre(cell).distance_to(middle), cell))
        return Frontier(
            self._grid.centre(cell), len(group) * self._grid.cell_size, self._seen[cell]
        )


class MappingWorld(HouseWorld):
    def __init__(self, house: House, start: Point2D, *, scan_range: Metres = SCAN_RANGE_M) -> None:
        if scan_range <= 0:
            msg = f"The scan range must be greater than 0, got {scan_range}."
            raise ValueError(msg)
        super().__init__(house, start)
        self._scan_range = scan_range
        self.map = SeenMap(house, self._grid)
        self.scans: list[tuple[int, tuple[Cell, ...]]] = []
        self._scan()

    @property
    def grid(self) -> NavGrid:
        return self._grid

    def known_map(self) -> KnownMap:
        return self.map.known_map()

    def area_at(self, point: Point2D) -> str | None:
        room = self._house.room_at(point)
        return None if room is None else self.map.area_of_room(room.id)

    def distances_on_map(self, points: Sequence[Point2D]) -> tuple[Metres | None, ...]:
        here = self._grid.cell_of(self._position)
        distances, _ = self._grid.distances_within(here, self.map.cells)
        goals = (self._grid.snap_to_cell(point) for point in points)
        return tuple(None if goal is None else distances.get(goal) for goal in goals)

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        if timeout_s <= 0:
            msg = f"Timeout must be greater than 0, got {timeout_s} s."
            raise ValueError(msg)
        goal_cell = self._grid.snap_to_cell(Point2D(goal.x, goal.y))
        if goal_cell is None:
            return NavResult(NavStatus.BLOCKED, self.pose(), 0.0)
        aim = self._grid.centre(goal_cell)
        goal_room = self._grid.room_of(goal_cell)
        driven = since_scan = 0.0
        while True:
            here = self._grid.cell_of(self._position)
            distances, previous = self._grid.distances_within(here, self.map.cells)
            best = min(
                distances,
                key=lambda cell: (
                    self._grid.room_of(cell) != goal_room,
                    self._grid.centre(cell).distance_to(aim),
                    distances[cell],
                ),
            )
            if best == here:
                break
            for cell in _cells_between(here, best, previous):
                point = self._grid.centre(cell)
                step = self._position.distance_to(point)
                if (driven + step) / self._speed_mps > timeout_s:
                    self._finish_drive(driven, timeout_s)
                    self._scan()
                    return NavResult(NavStatus.TIMED_OUT, self.pose(), timeout_s)
                self._yaw = math.atan2(point.y - self._position.y, point.x - self._position.x)
                self._position = point
                self.trail.append(point)
                driven += step
                since_scan += step
                if since_scan >= SCAN_EVERY_M:
                    self._scan()
                    since_scan = 0.0
            self._scan()
        arrived = self._grid.cell_of(self._position) == goal_cell
        if arrived:
            self._yaw = goal.yaw
        duration_s = driven / self._speed_mps
        self._finish_drive(driven, duration_s)
        return NavResult(
            NavStatus.ARRIVED if arrived else NavStatus.BLOCKED, self.pose(), duration_s
        )

    def look_around(self) -> tuple[Detection, ...]:
        seen = super().look_around()
        through_doors = (
            Detection(item.kind, item.position)
            for item in self._house.items
            if is_in_sight_through_a_door(self._house, self._position, item, self._scan_range)
        )
        return tuple(dict.fromkeys((*seen, *through_doors)))

    def _scan(self) -> None:
        eye = self._position
        new = sorted(
            scan(self._grid, eye, self._scan_range) - self.map.cells.keys(),
            key=lambda cell: (self._grid.centre(cell).distance_to(eye), cell),
        )
        if new:
            self.map.add(new)
            self.scans.append((len(self.trail) - 1, tuple(new)))


def _cells_between(start: Cell, end: Cell, previous: dict[Cell, Cell]) -> list[Cell]:
    cells = [end]
    while cells[-1] != start:
        cells.append(previous[cells[-1]])
    return cells[-2::-1]
