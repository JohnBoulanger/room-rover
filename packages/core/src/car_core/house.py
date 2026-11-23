from dataclasses import dataclass

from car_core.geometry import Metres, Point2D, step_crosses_segment


@dataclass(frozen=True, slots=True)
class Room:
    id: str
    kind: str
    outline: tuple[Point2D, ...]

    def contains(self, point: Point2D) -> bool:
        inside = False
        corners = self.outline
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True):
            edge_spans_point = (start.y > point.y) != (end.y > point.y)
            if edge_spans_point:
                edge_x = start.x + (point.y - start.y) * (end.x - start.x) / (end.y - start.y)
                if point.x < edge_x:
                    inside = not inside
        return inside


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
