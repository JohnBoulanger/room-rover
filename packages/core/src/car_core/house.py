"""An `Item` with a `holder_id` sits on or in a piece of furniture. An `Item` without one stands on
the floor.

The `height` of an `Item` is the height of its centre above the floor, in metres. For a ProcTHOR
house it is the `y` of the object position.
"""

from dataclasses import dataclass

from car_core.geometry import Metres, Point2D, step_crosses_segment

FURNITURE_KINDS = frozenset(
    {
        "ArmChair",
        "Bed",
        "Box",
        "Chair",
        "CoffeeTable",
        "CounterTop",
        "Desk",
        "DiningTable",
        "Dresser",
        "Fridge",
        "GarbageCan",
        "Ottoman",
        "ShelvingUnit",
        "SideTable",
        "Sink",
        "Sofa",
        "TVStand",
        "Toilet",
    }
)


@dataclass(frozen=True, slots=True)
class Room:
    id: str
    kind: str
    outline: tuple[Point2D, ...]

    def _edges(self) -> list[tuple[Point2D, Point2D]]:
        corners = self.outline
        return list(zip(corners, corners[1:] + corners[:1], strict=True))

    def contains(self, point: Point2D) -> bool:
        if not self.outline:
            return False
        x, y = point.x, point.y
        inside = False
        start = self.outline[-1]
        for end in self.outline:
            if (start.y > y) != (end.y > y):
                edge_x = start.x + (y - start.y) * (end.x - start.x) / (end.y - start.y)
                if x < edge_x:
                    inside = not inside
            start = end
        return inside

    def inside_point(self) -> Point2D:
        six_areas = x_sum = y_sum = 0.0
        for start, end in self._edges():
            cross = start.x * end.y - end.x * start.y
            six_areas += 3 * cross
            x_sum += (start.x + end.x) * cross
            y_sum += (start.y + end.y) * cross
        centroid = Point2D(x_sum / six_areas, y_sum / six_areas)
        if self.contains(centroid):
            return centroid
        crossings = sorted(
            start.x + (centroid.y - start.y) * (end.x - start.x) / (end.y - start.y)
            for start, end in self._edges()
            if (start.y > centroid.y) != (end.y > centroid.y)
        )
        left, right = max(
            zip(crossings[::2], crossings[1::2], strict=True), key=lambda span: span[1] - span[0]
        )
        return Point2D((left + right) / 2, centroid.y)


@dataclass(frozen=True, slots=True)
class Opening:
    room_a: str
    room_b: str
    start: Point2D
    end: Point2D

    def joins(self, first_room: str, second_room: str) -> bool:
        return {self.room_a, self.room_b} == {first_room, second_room}


@dataclass(frozen=True, slots=True)
class Item:
    id: str
    kind: str
    position: Point2D
    height: Metres
    room_id: str
    holder_id: str | None = None
    footprint: tuple[Point2D, ...] = ()


@dataclass(frozen=True, slots=True)
class House:
    rooms: tuple[Room, ...]
    openings: tuple[Opening, ...]
    items: tuple[Item, ...]

    def room_at(self, point: Point2D) -> Room | None:
        for room in self.rooms:
            if room.contains(point):
                return room
        return None

    def has_opening_across(
        self, first_room: str, second_room: str, step_start: Point2D, step_end: Point2D
    ) -> bool:
        return any(
            opening.joins(first_room, second_room)
            and step_crosses_segment(step_start, step_end, opening.start, opening.end)
            for opening in self.openings
        )
