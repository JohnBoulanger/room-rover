"""A `NavGrid` path length is the sum of straight and diagonal steps between cell centres. It can
be up to about 8% longer than the straight line. A cell is blocked when its centre is less than
0.15 m (`CAR_CLEARANCE_M`) from the footprint of a floor item whose box starts below 0.33 m
(`CAR_TOP_M`). A blocked cell belongs to no room, so no path, start point, or stop lies on it
(decision 0043).
"""

import functools
import heapq
import math
from collections.abc import Collection, Iterator

from car_core import House, Item, Metres, Point2D

from car_sim.footprints import CAR_CLEARANCE_M, distance_to_footprint

type Cell = tuple[int, int]

DEFAULT_CELL_SIZE: Metres = 0.25
SNAP_RADIUS_CELLS = 2
STRAIGHT_STEPS: tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL_STEPS: tuple[Cell, ...] = ((1, 1), (1, -1), (-1, 1), (-1, -1))


class NavGrid:
    def __init__(self, house: House, *, cell_size: Metres = DEFAULT_CELL_SIZE) -> None:
        if cell_size <= 0:
            msg = f"The cell size must be greater than 0, got {cell_size} m."
            raise ValueError(msg)
        self._house = house
        self._cell_size = cell_size
        self._room_of: dict[Cell, str] = {}
        self._distances: dict[Cell, dict[Cell, Metres]] = {}
        self._previous: dict[Cell, dict[Cell, Cell]] = {}
        self._steps: dict[Cell, tuple[tuple[Cell, Metres], ...]] = {}
        self._passages: dict[tuple[Cell, Cell], tuple[Cell, ...] | None] = {}
        self._centres: dict[Cell, Point2D] = {}
        self._snaps: dict[Point2D, Cell | None] = {}
        for room in house.rooms:
            columns = [corner.x / cell_size for corner in room.outline]
            rows = [corner.y / cell_size for corner in room.outline]
            for column in range(math.floor(min(columns)), math.ceil(max(columns))):
                for row in range(math.floor(min(rows)), math.ceil(max(rows))):
                    cell = (column, row)
                    if cell not in self._room_of and room.contains(self.centre(cell)):
                        self._room_of[cell] = room.id
        self._blocked: dict[Cell, str] = {}
        for item in house.items:
            if item.footprint:
                self._block_cells_under(item)
        self._cells_of_room: dict[str, list[Cell]] = {}
        for cell, room_id in sorted(self._room_of.items()):
            self._cells_of_room.setdefault(room_id, []).append(cell)

    def _block_cells_under(self, item: Item) -> None:
        reach = CAR_CLEARANCE_M + self._cell_size
        columns = [corner.x / self._cell_size for corner in item.footprint]
        rows = [corner.y / self._cell_size for corner in item.footprint]
        margin = math.ceil(reach / self._cell_size)
        for column in range(math.floor(min(columns)) - margin, math.ceil(max(columns)) + margin):
            for row in range(math.floor(min(rows)) - margin, math.ceil(max(rows)) + margin):
                cell = (column, row)
                room = self._room_of.get(cell)
                near = distance_to_footprint(self.centre(cell), item.footprint) < CAR_CLEARANCE_M
                if room is not None and near:
                    self._blocked[cell] = room
                    del self._room_of[cell]

    @property
    def cell_size(self) -> Metres:
        return self._cell_size

    def cell_of(self, point: Point2D) -> Cell:
        return (math.floor(point.x / self._cell_size), math.floor(point.y / self._cell_size))

    def room_of(self, cell: Cell) -> str | None:
        return self._room_of.get(cell)

    def is_blocked(self, point: Point2D) -> bool:
        return self.cell_of(point) in self._blocked

    def blocked_cells(self) -> frozenset[Cell]:
        return frozenset(self._blocked)

    def can_pass(self, cell: Cell, neighbour: Cell) -> bool:
        return self.passage(cell, neighbour) is not None

    def passage(self, cell: Cell, neighbour: Cell) -> tuple[Cell, ...] | None:
        key = (cell, neighbour)
        if key not in self._passages:
            self._passages[key] = self._find_passage(cell, neighbour)
        return self._passages[key]

    def _find_passage(self, cell: Cell, neighbour: Cell) -> tuple[Cell, ...] | None:
        if neighbour[0] == cell[0] or neighbour[1] == cell[1]:
            can_step = cell in self._room_of and self._can_step_straight(cell, neighbour)
            return (neighbour,) if can_step else None
        corners = ((neighbour[0], cell[1]), (cell[0], neighbour[1]))
        return next(
            (
                (corner, neighbour)
                for corner in corners
                if self.can_pass(cell, corner) and self.can_pass(corner, neighbour)
            ),
            None,
        )

    def centre(self, cell: Cell) -> Point2D:
        centre = self._centres.get(cell)
        if centre is None:
            size = self._cell_size
            centre = self._centres[cell] = Point2D((cell[0] + 0.5) * size, (cell[1] + 0.5) * size)
        return centre

    def centres(self) -> tuple[Point2D, ...]:
        return tuple(self.centre(cell) for cell in sorted(self._room_of))

    def snap_to_cell(self, point: Point2D) -> Cell | None:
        if point not in self._snaps:
            self._snaps[point] = self._find_cell(point)
        return self._snaps[point]

    def _find_cell(self, point: Point2D) -> Cell | None:
        room = self._house.room_at(point)
        column = math.floor(point.x / self._cell_size)
        row = math.floor(point.y / self._cell_size)
        reach = range(-SNAP_RADIUS_CELLS, SNAP_RADIUS_CELLS + 1)
        nearby = [
            cell
            for cell in ((column + d_column, row + d_row) for d_column in reach for d_row in reach)
            if cell in self._room_of and (room is None or self._room_of[cell] == room.id)
        ]
        if not nearby and room is not None:
            nearby = self._cells_of_room.get(room.id, [])
        if not nearby:
            return None
        return min(nearby, key=lambda cell: self.centre(cell).distance_to(point))

    def stop_cell(self, first: Cell, goal: Point2D) -> Cell | None:
        last = self.snap_to_cell(goal)
        if last is None:
            return None
        reachable = self._distances_from(first)
        if last in reachable or not self.is_blocked(goal):
            return last if last in reachable else None
        room = self._room_of[last]
        return min(
            (cell for cell in self._cells_of_room[room] if cell in reachable),
            key=lambda cell: (self.centre(cell).distance_to(goal), cell),
            default=None,
        )

    def path_length(self, start: Point2D, goal: Point2D) -> Metres | None:
        first = self.snap_to_cell(start)
        if first is None:
            return None
        last = self.stop_cell(first, goal)
        return None if last is None else self._distances_from(first)[last]

    def path(self, start: Point2D, goal: Point2D) -> tuple[Point2D, ...] | None:
        first = self.snap_to_cell(start)
        last = None if first is None else self.stop_cell(first, goal)
        if first is None or last is None:
            return None
        previous = self._previous[first]
        cells = [last]
        while cells[-1] != first:
            cells.append(previous[cells[-1]])
        return tuple(self.centre(cell) for cell in reversed(cells))

    def reachable_rooms(self, start: Point2D) -> frozenset[str]:
        first = self.snap_to_cell(start)
        if first is None:
            return frozenset()
        return frozenset(self._room_of[cell] for cell in self._distances_from(first))

    def distances_within(
        self, start: Cell, allowed: Collection[Cell]
    ) -> tuple[dict[Cell, Metres], dict[Cell, Cell]]:
        return self._search(start, allowed)

    def _distances_from(self, start: Cell) -> dict[Cell, Metres]:
        known = self._distances.get(start)
        if known is not None:
            return known
        best, previous = self._search(start, None)
        self._distances[start] = best
        self._previous[start] = previous
        return best

    def _search(
        self, start: Cell, allowed: Collection[Cell] | None
    ) -> tuple[dict[Cell, Metres], dict[Cell, Cell]]:
        best: dict[Cell, Metres] = {start: 0.0}
        previous: dict[Cell, Cell] = {}
        queue: list[tuple[Metres, Cell]] = [(0.0, start)]
        while queue:
            distance, cell = heapq.heappop(queue)
            if distance > best[cell]:
                continue
            steps = self._steps.get(cell)
            if steps is None:
                steps = self._steps[cell] = tuple(self._steps_from(cell))
            for neighbour, step_length in steps:
                if allowed is not None and neighbour not in allowed:
                    continue
                candidate = distance + step_length
                if candidate < best.get(neighbour, math.inf):
                    best[neighbour] = candidate
                    previous[neighbour] = cell
                    heapq.heappush(queue, (candidate, neighbour))
        return best, previous

    def _steps_from(self, cell: Cell) -> Iterator[tuple[Cell, Metres]]:
        column, row = cell
        room = self._room_of[cell]
        for d_column, d_row in STRAIGHT_STEPS:
            neighbour = (column + d_column, row + d_row)
            if self._can_step_straight(cell, neighbour):
                yield neighbour, self._cell_size
        for d_column, d_row in DIAGONAL_STEPS:
            corner_cells = (
                (column + d_column, row + d_row),
                (column + d_column, row),
                (column, row + d_row),
            )
            if all(self._room_of.get(corner_cell) == room for corner_cell in corner_cells):
                yield corner_cells[0], self._cell_size * math.sqrt(2)

    def _can_step_straight(self, cell: Cell, neighbour: Cell) -> bool:
        room = self._room_of[cell]
        other_room = self._room_of.get(neighbour)
        if other_room is None:
            return False
        if other_room == room:
            return True
        return self._house.has_opening_across(
            room, other_room, self.centre(cell), self.centre(neighbour)
        )


@functools.cache
def grid_of(house: House) -> NavGrid:
    """Give one shared grid for each house, so its found paths serve every trial in the house."""
    return NavGrid(house)
