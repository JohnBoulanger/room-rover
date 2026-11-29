import random
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from car_core import House, Item, Metres, Point2D
from car_sim import DEFAULT_SIGHT_RANGE, NavGrid, is_in_sight, items_in_the_open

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
MAX_SEED = 2**32


class TaskKind(StrEnum):
    FIND_ONE = "find_one"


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


def target_kinds(house: House) -> tuple[str, ...]:
    kinds = {
        item.kind
        for item in items_in_the_open(house)
        if item.holder_id is not None and item.kind not in FURNITURE_KINDS
    }
    return tuple(sorted(kinds))


def is_in_view(house: House, eye: Point2D, item: Item) -> bool:
    return is_in_sight(house, eye, item, DEFAULT_SIGHT_RANGE)


def nearest_viewpoint(
    house: House, grid: NavGrid, start: Point2D, target_kind: str
) -> Viewpoint | None:
    targets = [item for item in items_in_the_open(house) if item.kind == target_kind]
    viewpoints = [
        Viewpoint(centre, path_m)
        for centre in grid.centres()
        if any(is_in_view(house, centre, target) for target in targets)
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
    grid = NavGrid(house)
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
