import heapq
import math
from collections.abc import Collection, Iterator

from car_core import House, Metres, Point2D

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
        for room in house.rooms:
            columns = [corner.x / cell_size for corner in room.outline]
            rows = [corner.y / cell_size for corner in room.outline]
            for column in range(math.floor(min(columns)), math.ceil(max(columns))):
                for row in range(math.floor(min(rows)), math.ceil(max(rows))):
                    cell = (column, row)
                    if cell not in self._room_of and room.contains(self.centre(cell)):
                        self._room_of[cell] = room.id

    @property
    def cell_size(self) -> Metres:
        return self._cell_size

    def cell_of(self, point: Point2D) -> Cell:
        return (math.floor(point.x / self._cell_size), math.floor(point.y / self._cell_size))

    def room_of(self, cell: Cell) -> str | None:
        return self._room_of.get(cell)

    def can_pass(self, cell: Cell, neighbour: Cell) -> bool:
        return self.passage(cell, neighbour) is not None

    def passage(self, cell: Cell, neighbour: Cell) -> tuple[Cell, ...] | None:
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
        return Point2D((cell[0] + 0.5) * self._cell_size, (cell[1] + 0.5) * self._cell_size)

    def centres(self) -> tuple[Point2D, ...]:
        return tuple(self.centre(cell) for cell in sorted(self._room_of))

    def snap_to_cell(self, point: Point2D) -> Cell | None:
        room = self._house.room_at(point)
        column = math.floor(point.x / self._cell_size)
        row = math.floor(point.y / self._cell_size)
        reach = range(-SNAP_RADIUS_CELLS, SNAP_RADIUS_CELLS + 1)
        nearby = [
            cell
            for cell in ((column + d_column, row + d_row) for d_column in reach for d_row in reach)
            if cell in self._room_of and (room is None or self._room_of[cell] == room.id)
        ]
        if not nearby:
            return None
        return min(nearby, key=lambda cell: self.centre(cell).distance_to(point))

    def path_length(self, start: Point2D, goal: Point2D) -> Metres | None:
        first = self.snap_to_cell(start)
        last = self.snap_to_cell(goal)
        if first is None or last is None:
            return None
        return self._distances_from(first).get(last)

    def path(self, start: Point2D, goal: Point2D) -> tuple[Point2D, ...] | None:
        first = self.snap_to_cell(start)
        last = self.snap_to_cell(goal)
        if first is None or last is None or last not in self._distances_from(first):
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
            for neighbour, step_length in self._steps_from(cell):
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
