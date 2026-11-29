import random

from car_core import FURNITURE_KINDS, Detection, House, Point2D, Sighting
from car_sim import HouseWorld, NavGrid

from car_evals.baselines import HomeMap, nearest_room_first
from car_evals.tasks import SearchTask, TaskKind, is_valid_task, known_part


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


def find_again_task(task: SearchTask, house: House) -> SearchTask | None:
    grid = NavGrid(house)
    end, sightings = tour(task, house, grid)
    kinds = sorted({sighting.kind for sighting in sightings} - {task.target_kind})
    random.Random(f"find again {task.seed}").shuffle(kinds)
    for target_kind in kinds:
        again = SearchTask(
            task.house_index, end, target_kind, TaskKind.FIND_AGAIN, task.seed, sightings
        )
        if is_valid_task(again, house, grid):
            return again
    return None
