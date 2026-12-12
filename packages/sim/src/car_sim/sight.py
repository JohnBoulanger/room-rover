"""A look measures the sight range on the floor plan, from the car to the centre of an item. The
line check walks in steps of 0.05 m at most, so it can be wrong by that distance at a wall
corner. Furniture never blocks the line.

The top of a piece of furniture is taken as two times its `height`. An item held by a dresser
with a `height` more than 0.03 m below that top is in a drawer. Decision 0019 has the
measurement.
"""

import math

from car_core import House, Item, Metres, Point2D

SIGHT_STEP: Metres = 0.05
CLOSED_HOLDER_KINDS = frozenset({"Fridge"})
DRAWER_HOLDER_KINDS = frozenset({"Dresser"})
TOP_TOLERANCE: Metres = 0.03


def has_clear_line(house: House, eye: Point2D, target: Point2D) -> bool:
    steps = max(1, math.ceil(eye.distance_to(target) / SIGHT_STEP))
    here = eye
    here_room = house.room_at(eye)
    for number in range(1, steps + 1):
        fraction = number / steps
        there = Point2D(
            eye.x + (target.x - eye.x) * fraction, eye.y + (target.y - eye.y) * fraction
        )
        there_room = house.room_at(there)
        if here_room is None or there_room is None:
            return False
        changes_room = here_room.id != there_room.id
        if changes_room and not house.has_opening_across(here_room.id, there_room.id, here, there):
            return False
        here, here_room = there, there_room
    return True


def is_shut_in(item: Item, holder: Item) -> bool:
    if holder.kind in CLOSED_HOLDER_KINDS:
        return True
    top_of_holder = 2 * holder.height
    return holder.kind in DRAWER_HOLDER_KINDS and item.height < top_of_holder - TOP_TOLERANCE


def items_in_the_open(house: House) -> tuple[Item, ...]:
    item_by_id = {item.id: item for item in house.items}
    return tuple(
        item
        for item in house.items
        if item.holder_id is None or not is_shut_in(item, item_by_id[item.holder_id])
    )


def is_in_sight(house: House, eye: Point2D, item: Item, sight_range: Metres) -> bool:
    if item.holder_id is None:
        room = house.room_at(eye)
        if room is not None and room.id == item.room_id:
            return True
    return eye.distance_to(item.position) <= sight_range and has_clear_line(
        house, eye, item.position
    )


def is_in_sight_through_a_door(house: House, eye: Point2D, item: Item, door_range: Metres) -> bool:
    return (
        item.holder_id is None
        and eye.distance_to(item.position) <= door_range
        and has_clear_line(house, eye, item.position)
    )


def visible_items(house: House, eye: Point2D, sight_range: Metres) -> tuple[Item, ...]:
    return tuple(
        item for item in items_in_the_open(house) if is_in_sight(house, eye, item, sight_range)
    )


def items_in_a_look(
    house: House, eye: Point2D, sight_range: Metres, door_range: Metres
) -> tuple[Item, ...]:
    through_doors = (
        item for item in house.items if is_in_sight_through_a_door(house, eye, item, door_range)
    )
    return tuple(dict.fromkeys((*visible_items(house, eye, sight_range), *through_doors)))
