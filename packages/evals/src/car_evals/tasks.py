"""The `house_index` of a `SearchTask` is the position of the house in the house file, and the
first house has the index 0.
"""

import random
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from car_core import FURNITURE_KINDS, House, Item, Metres, Point2D, Sighting
from car_sim import DEFAULT_SIGHT_RANGE, NavGrid, grid_of, is_in_sight, items_in_the_open

MAX_SEED = 2**32


class TaskKind(StrEnum):
    FIND_ONE = "find_one"
    FIND_AGAIN = "find_again"


class Condition(StrEnum):
    FURNITURE = "furniture"
    ROOMS = "rooms"


@dataclass(frozen=True, slots=True)
class SearchTask:
    house_index: int
    start: Point2D
    target_kind: str
    kind: TaskKind
    seed: int
    sightings: tuple[Sighting, ...] = ()
    moved: tuple[Item, ...] = ()


@dataclass(frozen=True, slots=True)
class Viewpoint:
    position: Point2D
    path_m: Metres


def known_part(house: House, condition: Condition = Condition.FURNITURE) -> House:
    furniture = tuple(
        item
        for item in house.items
        if condition is Condition.FURNITURE
        and item.holder_id is None
        and item.kind in FURNITURE_KINDS
    )
    return House(house.rooms, house.openings, furniture)


def house_with_moves(house: House, task: SearchTask) -> House:
    moved = {item.id: item for item in task.moved}
    items = tuple(moved.get(item.id, item) for item in house.items)
    return House(house.rooms, house.openings, items)


def target_kinds(house: House) -> tuple[str, ...]:
    kinds = {
        item.kind
        for item in items_in_the_open(house)
        if item.holder_id is not None and item.kind not in FURNITURE_KINDS
    }
    return tuple(sorted(kinds))


type InView = Callable[[House, Point2D, Item], bool]


def is_in_view(house: House, eye: Point2D, item: Item) -> bool:
    return is_in_sight(house, eye, item, DEFAULT_SIGHT_RANGE)


def nearest_viewpoint(
    house: House, grid: NavGrid, start: Point2D, target_kind: str, in_view: InView = is_in_view
) -> Viewpoint | None:
    targets = [item for item in items_in_the_open(house) if item.kind == target_kind]
    viewpoints = [
        Viewpoint(centre, path_m)
        for centre in grid.centres()
        if any(in_view(house, centre, target) for target in targets)
        and (path_m := grid.path_length(start, centre)) is not None
    ]
    return min(viewpoints, key=lambda viewpoint: viewpoint.path_m, default=None)


def goal_of_valid_task(task: SearchTask, house: House, grid: NavGrid) -> Viewpoint | None:
    viewpoint = nearest_viewpoint(house, grid, task.start, task.target_kind)
    target_is_a_small_object = task.target_kind in target_kinds(house)
    car_must_drive_to_see_it = viewpoint is not None and viewpoint.path_m > 0
    return viewpoint if target_is_a_small_object and car_must_drive_to_see_it else None


def is_valid_task(task: SearchTask, house: House, grid: NavGrid) -> bool:
    return goal_of_valid_task(task, house, grid) is not None


def make_task(house: House, house_index: int, seed: int) -> SearchTask | None:
    rng = random.Random(seed)
    grid = grid_of(house)
    centres = grid.centres()
    if not centres:
        return None
    start = rng.choice(centres)
    kinds = list(target_kinds(house))
    rng.shuffle(kinds)
    for target_kind in kinds:
        task = SearchTask(house_index, start, target_kind, TaskKind.FIND_ONE, seed)
        if is_valid_task(task, house, grid):
            return task
    return None


def make_tasks(houses: Iterable[House], tasks_per_house: int, seed: int) -> Iterator[SearchTask]:
    seeds = random.Random(seed)
    for house_index, house in enumerate(houses):
        for _ in range(tasks_per_house):
            task = make_task(house, house_index, seeds.randrange(MAX_SEED))
            if task is not None:
                yield task
