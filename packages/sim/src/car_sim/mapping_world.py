"""A `MappingWorld` is a `HouseWorld` in a home that the car does not know at the start (decision
0038). Its lidar scan casts 360 rays, one for each degree, in steps of half a grid cell, up to 6
m. A ray stops at a wall or a blocked cell and goes through a door, so the sides of furniture
are stored as walls. The car scans at the start, after each 0.5 m of a drive, at the end of each
leg of a drive, and when a drive times out. The car knows its exact position, so the map is a
map with known positions, not SLAM.

In a `MappingWorld`, an area is one room of the house record. The map names the areas `area_1`,
`area_2`, and so on, in the order that a scan first saw a cell of each room, the nearest cell
first. A scan records each wall that a ray hit, as the side between two cells (decision 0040). A
frontier is a group of seen cells, joined at sides or corners, where each cell has a side
neighbour that no scan saw, with no wall hit on that side. The house file is not read for unseen
cells, so a wall that no ray hit can show as a frontier. A group of one cell is not a frontier.
The position of a frontier is the cell of the group nearest to the middle of the group, and its
width is the number of cells times the cell size. The point of an area is its seen cell nearest
to the middle of its seen cells. The room border of each seen cell still comes from the house
file.

A drive in a `MappingWorld` plans only over seen cells. It drives to the seen cell nearest to
the goal, scans on the way, and plans again from there. It stops when it reaches the cell of the
goal (arrived) or when no seen cell is nearer to the goal than the car (blocked). For a goal on
a blocked cell, the stop is planned on the seen cells, and the drive arrives when the car is in
the room of the goal and within the distance of that stop plus 0.5 m (`STANDOFF_SLACK_M`). A
look also returns the floor things of other rooms within 6 m that no wall hides.
"""

import functools
import math
from collections.abc import Collection, Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from statistics import fmean

from car_core import (
    Area,
    Frontier,
    House,
    Item,
    KnownMap,
    Metres,
    NavResult,
    NavStatus,
    Point2D,
    Pose2D,
)

from car_sim.detector import Detector
from car_sim.house_world import HouseWorld
from car_sim.nav_grid import Cell, NavGrid
from car_sim.sight import items_in_a_look

SCAN_RANGE_M: Metres = 6.0
RAYS = 360
SCAN_EVERY_M: Metres = 0.5
MIN_FRONTIER_CELLS = 2
STANDOFF_SLACK_M: Metres = 0.5
STRAIGHT: tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
AROUND: tuple[Cell, ...] = (*STRAIGHT, (1, 1), (1, -1), (-1, 1), (-1, -1))

type Wall = tuple[Cell, Cell]


def _next_to(cell: Cell, step: Cell) -> Cell:
    return (cell[0] + step[0], cell[1] + step[1])


def wall_between(cell: Cell, neighbour: Cell) -> Wall:
    return (cell, neighbour) if cell <= neighbour else (neighbour, cell)


@dataclass(frozen=True, slots=True)
class Scan:
    cells: frozenset[Cell]
    walls: frozenset[Wall]


@dataclass(frozen=True, slots=True)
class MapScan:
    trail_index: int
    cells: tuple[Cell, ...]
    walls: tuple[Wall, ...]


def _walls_hit(grid: NavGrid, cell: Cell, there: Cell) -> set[Wall]:
    if there[0] == cell[0] or there[1] == cell[1]:
        return {wall_between(cell, there)}
    hit: set[Wall] = set()
    for corner in ((there[0], cell[1]), (cell[0], there[1])):
        if grid.can_pass(cell, corner):
            hit.add(wall_between(corner, there))
        else:
            hit.add(wall_between(cell, corner))
    return hit


RAY_DIRECTIONS: tuple[tuple[float, float], ...] = tuple(
    (math.cos(2 * math.pi * ray / RAYS), math.sin(2 * math.pi * ray / RAYS)) for ray in range(RAYS)
)


def scan(grid: NavGrid, eye: Point2D, scan_range: Metres = SCAN_RANGE_M) -> Scan:
    return _scan_of(grid, eye, scan_range)


@functools.lru_cache(maxsize=4096)
def _scan_of(grid: NavGrid, eye: Point2D, scan_range: Metres) -> Scan:
    start = grid.cell_of(eye)
    seen = {start}
    walls: set[Wall] = set()
    size = grid.cell_size
    ray_step = size / 2
    steps = range(1, math.floor(scan_range / ray_step) + 1)
    for cos, sin in RAY_DIRECTIONS:
        cell = start
        for step in steps:
            reach = step * ray_step
            there = (
                math.floor((eye.x + reach * cos) / size),
                math.floor((eye.y + reach * sin) / size),
            )
            if there == cell:
                continue
            passage = grid.passage(cell, there)
            if passage is None:
                walls.update(_walls_hit(grid, cell, there))
                break
            seen.update(passage)
            cell = there
    return Scan(frozenset(seen), frozenset(walls))


def frontier_groups(seen: Iterable[Cell], walls: Collection[Wall]) -> list[list[Cell]]:
    known = set(seen)
    edge = {
        cell
        for cell in known
        if any(
            neighbour not in known and wall_between(cell, neighbour) not in walls
            for neighbour in (_next_to(cell, step) for step in STRAIGHT)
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


def _middle_cell(grid: NavGrid, cells: Sequence[Cell]) -> Cell:
    centres = [grid.centre(cell) for cell in cells]
    middle = Point2D(fmean(point.x for point in centres), fmean(point.y for point in centres))
    return min(cells, key=lambda cell: (grid.centre(cell).distance_to(middle), cell))


class SeenMap:
    def __init__(self, grid: NavGrid) -> None:
        self._grid = grid
        self._seen: dict[Cell, str] = {}
        self._walls: set[Wall] = set()
        self._areas: dict[str, str] = {}

    @property
    def cells(self) -> Mapping[Cell, str]:
        return self._seen

    @property
    def walls(self) -> AbstractSet[Wall]:
        return self._walls

    def add(self, cells: Iterable[Cell], walls: Iterable[Wall]) -> None:
        for cell in cells:
            room = self._grid.room_of(cell)
            if room is not None and cell not in self._seen:
                self._seen[cell] = self._areas.setdefault(room, f"area_{len(self._areas) + 1}")
        self._walls.update(walls)

    def area_of_room(self, room_id: str) -> str | None:
        return self._areas.get(room_id)

    def room_of_area(self, area_id: str) -> str | None:
        return next((room for room, area in self._areas.items() if area == area_id), None)

    def known_map(self) -> KnownMap:
        cells_of_area: dict[str, list[Cell]] = {}
        for cell, area_id in self._seen.items():
            cells_of_area.setdefault(area_id, []).append(cell)
        areas = tuple(
            Area(area_id, self._grid.centre(_middle_cell(self._grid, cells_of_area[area_id])))
            for area_id in self._areas.values()
        )
        frontiers = tuple(
            self._frontier(group) for group in frontier_groups(self._seen, self._walls)
        )
        return KnownMap(areas, frontiers)

    def _frontier(self, group: Sequence[Cell]) -> Frontier:
        cell = _middle_cell(self._grid, group)
        return Frontier(
            self._grid.centre(cell), len(group) * self._grid.cell_size, self._seen[cell]
        )


class MappingWorld(HouseWorld):
    def __init__(
        self,
        house: House,
        start: Point2D,
        *,
        scan_range: Metres = SCAN_RANGE_M,
        detector: Detector | None = None,
    ) -> None:
        if scan_range <= 0:
            msg = f"The scan range must be greater than 0, got {scan_range}."
            raise ValueError(msg)
        super().__init__(house, start, detector=detector)
        self._scan_range = scan_range
        self.map = SeenMap(self._grid)
        self.scans: list[MapScan] = []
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
        goals = (self._stop_on_map(point, distances) for point in points)
        return tuple(None if goal is None else distances.get(goal) for goal in goals)

    def _stop_on_map(self, goal: Point2D, distances: Mapping[Cell, Metres]) -> Cell | None:
        goal_cell = self._grid.snap_to_cell(goal)
        if goal_cell is None or not self._grid.is_blocked(goal):
            return goal_cell
        room = self._grid.room_of(goal_cell)
        return min(
            (cell for cell in distances if self._grid.room_of(cell) == room),
            key=lambda cell: (self._grid.centre(cell).distance_to(goal), cell),
            default=goal_cell,
        )

    def go_to(self, goal: Pose2D, *, timeout_s: float) -> NavResult:
        if timeout_s <= 0:
            msg = f"Timeout must be greater than 0, got {timeout_s} s."
            raise ValueError(msg)
        target = Point2D(goal.x, goal.y)
        goal_cell = self._grid.snap_to_cell(target)
        if goal_cell is None:
            return NavResult(NavStatus.BLOCKED, self.pose(), 0.0)
        inside = self._grid.is_blocked(target)
        aim = target if inside else self._grid.centre(goal_cell)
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
        here = self._grid.cell_of(self._position)
        standoff = self._grid.centre(goal_cell).distance_to(target) + STANDOFF_SLACK_M
        arrived = here == goal_cell or (
            inside
            and self._grid.room_of(here) == goal_room
            and self._position.distance_to(target) <= standoff
        )
        if arrived:
            self._yaw = self._arrival_yaw(goal)
        duration_s = driven / self._speed_mps
        self._finish_drive(driven, duration_s)
        return NavResult(
            NavStatus.ARRIVED if arrived else NavStatus.BLOCKED, self.pose(), duration_s
        )

    def _items_in_view(self) -> tuple[Item, ...]:
        return items_in_a_look(self._house, self._position, self._sight_range, self._scan_range)

    def _scan(self) -> None:
        eye = self._position
        found = scan(self._grid, eye, self._scan_range)
        new = sorted(
            found.cells - self.map.cells.keys(),
            key=lambda cell: (self._grid.centre(cell).distance_to(eye), cell),
        )
        walls = sorted(found.walls - self.map.walls)
        if new or walls:
            self.map.add(new, walls)
            self.scans.append(MapScan(len(self.trail) - 1, tuple(new), tuple(walls)))


def _cells_between(start: Cell, end: Cell, previous: dict[Cell, Cell]) -> list[Cell]:
    cells = [end]
    while cells[-1] != start:
        cells.append(previous[cells[-1]])
    return cells[-2::-1]
