"""In a row task (`--row`), the SPL of a find is 1 when the target was found and both the shortest
path and the driven path are 0. The shortest path of each find starts where the car stopped
after the find before it, and it knows the whole house.

The program "nearest place first" looks at the start of each find. Then it drives to a thing of
the target kind that an earlier look saw, or else to the nearest open frontier or piece of
furniture that it has not driven to, by the path on the seen cells. It reports the first thing
of the target kind that a look returns.

With the detector of decision 0046, the shortest path still uses the 1.5 m rule, and a report
counts when a look of the find returned a target within 0.5 m.
"""

import random
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from statistics import fmean
from typing import Protocol

from car_agent import HomeNotes, explore
from car_core import FURNITURE_KINDS, Detection, House, Item, Metres, Point2D, Pose2D
from car_sim import (
    SCAN_RANGE_M,
    MappingWorld,
    MapScan,
    grid_of,
    is_in_sight_through_a_door,
)
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_evals.cost import Price
from car_evals.grader import ModelUse, Outcome, Report, grade
from car_evals.runner import never_stop, trial_detector
from car_evals.tasks import MAX_SEED, is_in_view, nearest_viewpoint, target_kinds

NAV_TIMEOUT_S = 600.0
NOT_FOUND = Report(found=None)
PLAIN_LIST = "nearest place first"
MODEL_AGENT = "model agent"
NO_NOTES = "model agent, no notes"


def is_in_row_view(house: House, eye: Point2D, item: Item) -> bool:
    return is_in_view(house, eye, item) or is_in_sight_through_a_door(
        house, eye, item, SCAN_RANGE_M
    )


@dataclass(frozen=True, slots=True)
class RowTask:
    house_index: int
    start: Point2D
    targets: tuple[str, ...]
    seed: int
    added: tuple[Item, ...] = ()


def house_of_task(task: RowTask, house: House) -> House:
    return House(house.rooms, house.openings, (*house.items, *task.added))


def make_row_task(house: House, house_index: int, seed: int, length: int) -> RowTask | None:
    rng = random.Random(seed)
    grid = grid_of(house)
    centres = grid.centres()
    if not centres:
        return None
    start = rng.choice(centres)
    kinds = list(target_kinds(house))
    rng.shuffle(kinds)
    targets: list[str] = []
    for kind in kinds:
        viewpoint = nearest_viewpoint(house, grid, start, kind, is_in_row_view)
        must_drive = viewpoint is not None and (bool(targets) or viewpoint.path_m > 0)
        if must_drive:
            targets.append(kind)
        if len(targets) == length:
            return RowTask(house_index, start, tuple(targets), seed)
    return None


def make_row_tasks(
    houses: Iterable[House], rows_per_house: int, seed: int, length: int
) -> Iterator[RowTask]:
    seeds = random.Random(seed)
    for house_index, house in enumerate(houses):
        for _ in range(rows_per_house):
            task = make_row_task(house, house_index, seeds.randrange(MAX_SEED), length)
            if task is not None:
                yield task


class RowSearcher(Protocol):
    def find(self, car: MappingWorld, target_kind: str) -> Report: ...

    def room_kinds(self) -> Mapping[str, str]: ...


@dataclass(frozen=True, slots=True)
class RowEntrant:
    name: str
    make: Callable[[], RowSearcher]
    new_for_each_find: bool = False


class NearestPlaceFirst:
    def __init__(self) -> None:
        self._seen: dict[Detection, None] = {}
        self._checked: set[Detection] = set()

    def room_kinds(self) -> Mapping[str, str]:
        return {}

    def find(self, car: MappingWorld, target_kind: str) -> Report:
        found = self._look(car, target_kind)
        while found is None:
            known = next((thing for thing in self._seen if thing.kind == target_kind), None)
            if known is not None:
                del self._seen[known]
                place = known.position
            else:
                place = self._nearest_place(car)
                if place is None:
                    return NOT_FOUND
            car.go_to(Pose2D(place.x, place.y), timeout_s=NAV_TIMEOUT_S)
            found = self._look(car, target_kind)
            self._checked.update(thing for thing in self._seen if thing.position == place)
        return Report(found=found)

    def _look(self, car: MappingWorld, target_kind: str) -> Detection | None:
        seen = car.look_around()
        self._seen.update(dict.fromkeys(seen))
        return next((thing for thing in seen if thing.kind == target_kind), None)

    def _nearest_place(self, car: MappingWorld) -> Point2D | None:
        frontiers = [frontier.position for frontier in car.known_map().frontiers]
        furniture = [
            thing.position
            for thing in self._seen
            if thing.kind in FURNITURE_KINDS and thing not in self._checked
        ]
        places = [*frontiers, *furniture]
        reachable = [
            (distance, place)
            for distance, place in zip(car.distances_on_map(places), places, strict=True)
            if distance is not None
        ]
        return min(reachable, key=lambda pair: pair[0], default=(0.0, None))[1]


class ModelSearcher:
    def __init__(
        self,
        model: Model,
        price: Price,
        limits: Limits,
        on_message: Callable[[Message], None] | None,
        *,
        detector: bool = False,
    ) -> None:
        self._model = model
        self._price = price
        self._limits = limits
        self._on_message = on_message
        self._detector = detector
        self._notes = HomeNotes()

    def room_kinds(self) -> Mapping[str, str]:
        return self._notes.room_kinds

    def find(self, car: MappingWorld, target_kind: str) -> Report:
        result = explore(
            car,
            target_kind,
            self._model,
            notes=self._notes,
            limits=self._limits,
            on_message=self._on_message,
            detector=self._detector,
        )
        return Report(result.found, ModelUse(result, self._price.cost_usd(result)))


PLAIN_LIST_ENTRANT = RowEntrant(PLAIN_LIST, NearestPlaceFirst)


def model_row_entrants(  # noqa: PLR0913
    model: Model,
    price: Price,
    limits: Limits,
    on_message: Callable[[Message], None] | None = None,
    *,
    no_notes: bool = False,
    detector: bool = False,
) -> list[RowEntrant]:
    def make() -> RowSearcher:
        return ModelSearcher(model, price, limits, on_message, detector=detector)

    entrants = [RowEntrant(MODEL_AGENT, make)]
    if no_notes:
        entrants.append(RowEntrant(NO_NOTES, make, new_for_each_find=True))
    return entrants


@dataclass(frozen=True, slots=True)
class FindTrial:
    number: int
    target_kind: str
    outcome: Outcome
    shortest_path_m: Metres
    path_m: Metres
    sim_time_s: float
    looks: int
    first_step: int
    model_use: ModelUse | None = None

    @property
    def spl(self) -> float:
        if self.outcome is not Outcome.SUCCESS:
            return 0.0
        longest = max(self.shortest_path_m, self.path_m)
        return 1.0 if longest == 0 else self.shortest_path_m / longest


@dataclass(frozen=True, slots=True)
class NamedArea:
    area_id: str
    room_kind: str
    given_kind: str | None


@dataclass(frozen=True, slots=True)
class RowTrial:
    task: RowTask
    searcher: str
    repeat: int
    finds: tuple[FindTrial, ...]
    trail: tuple[Point2D, ...]
    look_steps: tuple[int, ...]
    scans: tuple[MapScan, ...]
    areas: tuple[NamedArea, ...]


def run_find(  # noqa: PLR0913
    world: MappingWorld,
    house: House,
    searcher: RowSearcher,
    number: int,
    target_kind: str,
    *,
    detector: bool = False,
) -> FindTrial:
    world.target_kind = target_kind
    pose = world.pose()
    viewpoint = nearest_viewpoint(
        house, world.grid, Point2D(pose.x, pose.y), target_kind, is_in_row_view
    )
    first_look = len(world.look_steps)
    path_before = world.distance_driven
    time_before = world.clock.now()
    first_step = len(world.trail) - 1
    report = searcher.find(world, target_kind)
    looked_from = [world.trail[step] for step in world.look_steps[first_look:]]
    found_ids = frozenset[str]().union(*world.returned_ids[first_look:]) if detector else None
    return FindTrial(
        number=number,
        target_kind=target_kind,
        outcome=grade(report, target_kind, house, looked_from, is_in_row_view, found_ids=found_ids),
        shortest_path_m=0.0 if viewpoint is None else viewpoint.path_m,
        path_m=world.distance_driven - path_before,
        sim_time_s=world.clock.now() - time_before,
        looks=len(world.look_steps) - first_look,
        first_step=first_step,
        model_use=report.model_use,
    )


def named_areas(world: MappingWorld, house: House, given: Mapping[str, str]) -> list[NamedArea]:
    kinds = {room.id: room.kind for room in house.rooms}
    named: list[NamedArea] = []
    for area in world.known_map().areas:
        room = world.map.room_of_area(area.id)
        if room is not None:
            named.append(NamedArea(area.id, kinds[room], given.get(area.id)))
    return named


def run_row(
    task: RowTask,
    house: House,
    entrants: Iterable[RowEntrant],
    trials: int = 1,
    *,
    detector: bool = False,
) -> tuple[RowTrial, ...]:
    ran: list[RowTrial] = []
    for entrant in entrants:
        for repeat in range(trials):
            world = MappingWorld(
                house,
                task.start,
                detector=trial_detector(task.seed, repeat) if detector else None,
            )
            searcher = entrant.make()
            given: dict[str, str] = {}
            finds: list[FindTrial] = []
            for number, target_kind in enumerate(task.targets):
                if entrant.new_for_each_find and number > 0:
                    searcher = entrant.make()
                finds.append(
                    run_find(world, house, searcher, number, target_kind, detector=detector)
                )
                given.update(searcher.room_kinds())
            ran.append(
                RowTrial(
                    task=task,
                    searcher=entrant.name,
                    repeat=repeat,
                    finds=tuple(finds),
                    trail=tuple(world.trail),
                    look_steps=tuple(world.look_steps),
                    scans=tuple(world.scans),
                    areas=tuple(named_areas(world, house, given)),
                )
            )
    return tuple(ran)


def run_rows(  # noqa: PLR0913
    tasks: Iterable[RowTask],
    houses: Sequence[House],
    entrants: Sequence[RowEntrant],
    trials: int = 1,
    stop_before: Callable[[Sequence[RowTrial]], bool] = never_stop,
    *,
    detector: bool = False,
) -> tuple[RowTrial, ...]:
    ran: list[RowTrial] = []
    for task in tasks:
        house = house_of_task(task, houses[task.house_index])
        ran.extend(run_row(task, house, entrants, trials, detector=detector))
        if stop_before(ran):
            break
    return tuple(ran)


@dataclass(frozen=True, slots=True)
class FindSummary:
    searcher: str
    number: int
    trials: int
    success_rate: float
    spl: float
    mean_path_m: Metres
    mean_shortest_path_m: Metres
    mean_looks: float
    mean_model_calls: float
    mean_cost_usd: float


def _model_mean(finds: Sequence[FindTrial], value: Callable[[ModelUse], float]) -> float:
    return fmean(0.0 if find.model_use is None else value(find.model_use) for find in finds)


def summarise_rows(trials: Sequence[RowTrial]) -> tuple[FindSummary, ...]:
    groups: dict[tuple[str, int], list[FindTrial]] = {}
    for trial in trials:
        for find in trial.finds:
            groups.setdefault((trial.searcher, find.number), []).append(find)
    return tuple(
        FindSummary(
            searcher=searcher,
            number=number,
            trials=len(finds),
            success_rate=fmean(find.outcome is Outcome.SUCCESS for find in finds),
            spl=fmean(find.spl for find in finds),
            mean_path_m=fmean(find.path_m for find in finds),
            mean_shortest_path_m=fmean(find.shortest_path_m for find in finds),
            mean_looks=fmean(find.looks for find in finds),
            mean_model_calls=_model_mean(finds, lambda use: use.search.model_calls),
            mean_cost_usd=_model_mean(finds, lambda use: use.cost_usd),
        )
        for (searcher, number), finds in groups.items()
    )


@dataclass(frozen=True, slots=True)
class NamingCount:
    areas: int
    named: int
    right: int


def rooms_named_right(trials: Sequence[RowTrial]) -> dict[str, NamingCount]:
    counts: dict[str, NamingCount] = {}
    for trial in trials:
        count = counts.get(trial.searcher, NamingCount(0, 0, 0))
        counts[trial.searcher] = NamingCount(
            areas=count.areas + len(trial.areas),
            named=count.named + sum(area.given_kind is not None for area in trial.areas),
            right=count.right + sum(area.given_kind == area.room_kind for area in trial.areas),
        )
    return counts
