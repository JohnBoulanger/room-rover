import random
from dataclasses import replace

from car_core import FURNITURE_KINDS, Detection, House, Item, Point2D, Sighting
from car_sim import CLOSED_HOLDER_KINDS, HouseWorld, NavGrid, grid_of

from car_evals.baselines import HomeMap, nearest_room_first
from car_evals.tasks import SearchTask, TaskKind, house_with_moves, is_valid_task, known_part

MOVE_PROBABILITY = 0.5


class TourCar(HouseWorld):
    def __init__(self, house: House, start: Point2D) -> None:
        super().__init__(house, start)
        self.seen: list[Detection] = []

    def look_around(self) -> tuple[Detection, ...]:
        seen = super().look_around()
        self.seen.extend(seen)
        return seen


def tour(task: SearchTask, house: House, grid: NavGrid) -> tuple[Point2D, tuple[Sighting, ...]]:
    car = TourCar(house, task.start)
    nearest_room_first(
        car, HomeMap(known_part(house), grid), task.target_kind, random.Random(task.seed)
    )
    small = {
        Sighting(item.kind, item.position)
        for item in house.items
        if item.holder_id is not None and item.kind not in FURNITURE_KINDS
    }
    seen = (Sighting(thing.kind, thing.position) for thing in car.seen)
    end = car.pose()
    return Point2D(end.x, end.y), tuple(dict.fromkeys(thing for thing in seen if thing in small))


def seen_targets(task: SearchTask, house: House) -> tuple[Item, ...]:
    targets = [item for item in house.items if item.kind == task.target_kind]
    nearest = (
        min(targets, key=lambda item: item.position.distance_to(sighting.position))
        for sighting in task.sightings
        if sighting.kind == task.target_kind
    )
    return tuple(dict.fromkeys(nearest))


def put_on(item: Item, holder: Item) -> Item:
    on_top = 2 * holder.height
    return replace(
        item, position=holder.position, height=on_top, room_id=holder.room_id, holder_id=holder.id
    )


def move_the_target(task: SearchTask, house: House, grid: NavGrid) -> SearchTask:
    rng = random.Random(f"moved {task.seed}")
    if rng.random() >= MOVE_PROBABILITY:
        return task
    seen = seen_targets(task, house)
    rooms = {item.room_id for item in seen}
    holders = [
        item
        for item in house.items
        if item.holder_id is None
        and item.kind in FURNITURE_KINDS - CLOSED_HOLDER_KINDS
        and item.room_id not in rooms
    ]
    rng.shuffle(holders)
    for holder in holders:
        moved = replace(task, moved=tuple(put_on(item, holder) for item in seen))
        if is_valid_task(moved, house_with_moves(house, moved), grid):
            return moved
    return task


def find_again_task(task: SearchTask, house: House, *, moved: bool = False) -> SearchTask | None:
    grid = grid_of(house)
    end, sightings = tour(task, house, grid)
    kinds = sorted({sighting.kind for sighting in sightings} - {task.target_kind})
    random.Random(f"find again {task.seed}").shuffle(kinds)
    for target_kind in kinds:
        again = SearchTask(
            task.house_index, end, target_kind, TaskKind.FIND_AGAIN, task.seed, sightings
        )
        if is_valid_task(again, house, grid):
            return move_the_target(again, house, grid) if moved else again
    return None
