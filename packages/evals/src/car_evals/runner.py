"""The SPL of a trial is 0 on a failure. On a success it is the shortest path divided by the longer
of the shortest path and the driven path. The shortest path goes from the start to the nearest
cell from which a look returns a target by the 1.5 m rule, also with the detector of decision
0046. With the detector, a report counts when a look of the trial returned a target within 0.5 m.
"""

import random
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from statistics import fmean
from typing import Protocol

from car_agent import SearchResult, rated_search, search
from car_core import Car, House, Metres, Point2D, Sighting
from car_sim import Detector, Fault, Faults, HouseWorld, grid_of
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_evals.baselines import HomeMap, Searcher, nearest_room_first, perfect, random_room_order
from car_evals.cost import Price
from car_evals.grader import ModelUse, Outcome, Report, grade
from car_evals.tasks import (
    Condition,
    SearchTask,
    goal_of_valid_task,
    house_with_moves,
    known_part,
)


@dataclass(frozen=True, slots=True)
class Entrant:
    name: str
    search: Searcher
    knows_every_item: bool = False
    uses_memory: bool = False


BASELINES = (
    Entrant("random room order", random_room_order),
    Entrant("nearest room first", nearest_room_first),
    Entrant("perfect searcher", perfect, knows_every_item=True),
)
MODEL_AGENT = "model agent"
RATED_AGENT = "rated agent"


class AgentSearch(Protocol):
    def __call__(  # noqa: PLR0913
        self,
        car: Car,
        house: House,
        target_kind: str,
        model: Model,
        *,
        limits: Limits,
        on_message: Callable[[Message], None] | None,
        memory: Sequence[Sighting],
    ) -> SearchResult: ...


DESIGNS: dict[str, tuple[str, AgentSearch]] = {
    "loop": (MODEL_AGENT, search),
    "rated": (RATED_AGENT, rated_search),
}


def search_with_a_detector(  # noqa: PLR0913
    car: Car,
    house: House,
    target_kind: str,
    model: Model,
    *,
    limits: Limits,
    on_message: Callable[[Message], None] | None,
    memory: Sequence[Sighting],
) -> SearchResult:
    return search(
        car,
        house,
        target_kind,
        model,
        limits=limits,
        on_message=on_message,
        memory=memory,
        detector=True,
    )


def model_entrant(  # noqa: PLR0913
    model: Model,
    price: Price,
    limits: Limits,
    on_message: Callable[[Message], None] | None = None,
    design: str = "loop",
    *,
    detector: bool = False,
) -> Entrant:
    name, agent_search = DESIGNS[design]
    if detector and design == "loop":
        agent_search = search_with_a_detector

    def search_with_the_model(
        car: Car, home: HomeMap, target_kind: str, _rng: random.Random
    ) -> Report:
        result = agent_search(
            car,
            home.house,
            target_kind,
            model,
            limits=limits,
            on_message=on_message,
            memory=home.memory,
        )
        return Report(result.found, ModelUse(result, price.cost_usd(result)))

    return Entrant(name, search_with_the_model, uses_memory=True)


@dataclass(frozen=True, slots=True)
class Trial:
    task: SearchTask
    searcher: str
    repeat: int
    outcome: Outcome
    shortest_path_m: Metres
    path_m: Metres
    sim_time_s: float
    looks: int
    trail: tuple[Point2D, ...]
    look_steps: tuple[int, ...]
    model_use: ModelUse | None = None
    faults_met: Mapping[Fault, int] = field(default_factory=dict[Fault, int])
    memory: tuple[Sighting, ...] = ()

    @property
    def spl(self) -> float:
        if self.outcome is not Outcome.SUCCESS:
            return 0.0
        return self.shortest_path_m / max(self.shortest_path_m, self.path_m)


@dataclass(frozen=True, slots=True)
class Summary:
    searcher: str
    trials: int
    success_rate: float
    pass_k: float
    spl: float
    false_find_rate: float
    mean_path_m: Metres
    mean_sim_time_s: float
    mean_looks: float
    mean_model_calls: float
    mean_input_tokens: float
    mean_output_tokens: float
    mean_cost_usd: float


def searcher_rng(task: SearchTask) -> random.Random:
    return random.Random(f"searcher {task.seed}")


def trial_faults(task: SearchTask, repeat: int) -> Faults:
    return Faults(task.target_kind, seed=f"faults {task.seed} {repeat}")


def trial_detector(seed: int, repeat: int) -> Detector:
    return Detector(f"detector {seed} {repeat}")


def run_task(  # noqa: PLR0913
    task: SearchTask,
    house: House,
    entrants: Iterable[Entrant],
    trials: int = 1,
    *,
    condition: Condition = Condition.FURNITURE,
    faults: bool = False,
    memory: bool = False,
    detector: bool = False,
) -> tuple[Trial, ...]:
    house = house_with_moves(house, task)
    full_map = HomeMap(house, grid_of(house))
    known_map = HomeMap(known_part(house, condition), full_map.grid)
    shortest = goal_of_valid_task(task, house, full_map.grid)
    if shortest is None:
        msg = (
            f"The task is not valid: the car must drive to see a small object, "
            f"got a {task.target_kind} in house {task.house_index}."
        )
        raise ValueError(msg)
    graded: list[Trial] = []
    for entrant in entrants:
        home = full_map if entrant.knows_every_item else known_map
        if memory and entrant.uses_memory:
            home = replace(home, memory=task.sightings)
        rng = searcher_rng(task)
        for repeat in range(trials):
            world = HouseWorld(
                house,
                task.start,
                faults=trial_faults(task, repeat) if faults else None,
                detector=trial_detector(task.seed, repeat) if detector else None,
                target_kind=task.target_kind,
            )
            report = entrant.search(world, home, task.target_kind, rng)
            looked_from = [world.trail[step] for step in world.look_steps]
            found_ids = frozenset[str]().union(*world.returned_ids) if detector else None
            graded.append(
                Trial(
                    task=task,
                    searcher=entrant.name,
                    repeat=repeat,
                    outcome=grade(
                        report, task.target_kind, house, looked_from, found_ids=found_ids
                    ),
                    shortest_path_m=shortest.path_m,
                    path_m=world.distance_driven,
                    sim_time_s=world.clock.now(),
                    looks=len(world.look_steps),
                    trail=tuple(world.trail),
                    look_steps=tuple(world.look_steps),
                    model_use=report.model_use,
                    faults_met=dict(world.faults_met),
                    memory=home.memory,
                )
            )
    return tuple(graded)


def never_stop(_trials: Sequence[object]) -> bool:
    return False


def run_tasks(  # noqa: PLR0913
    tasks: Iterable[SearchTask],
    houses: Sequence[House],
    entrants: Sequence[Entrant],
    trials: int = 1,
    stop_before: Callable[[Sequence[Trial]], bool] = never_stop,
    *,
    condition: Condition = Condition.FURNITURE,
    faults: bool = False,
    memory: bool = False,
    detector: bool = False,
) -> tuple[Trial, ...]:
    ran: list[Trial] = []
    for task in tasks:
        house = houses[task.house_index]
        ran.extend(
            run_task(
                task,
                house,
                entrants,
                trials,
                condition=condition,
                faults=faults,
                memory=memory,
                detector=detector,
            )
        )
        if stop_before(ran):
            break
    return tuple(ran)


def _model_mean(group: Sequence[Trial], value: Callable[[ModelUse], float]) -> float:
    return fmean(0.0 if trial.model_use is None else value(trial.model_use) for trial in group)


def _pass_k(group: Sequence[Trial]) -> float:
    successes_by_task: dict[SearchTask, list[bool]] = {}
    for trial in group:
        successes_by_task.setdefault(trial.task, []).append(trial.outcome is Outcome.SUCCESS)
    return fmean(all(successes) for successes in successes_by_task.values())


def summarise(trials: Sequence[Trial]) -> tuple[Summary, ...]:
    by_searcher: dict[str, list[Trial]] = {}
    for trial in trials:
        by_searcher.setdefault(trial.searcher, []).append(trial)
    return tuple(
        Summary(
            searcher=searcher,
            trials=len(group),
            success_rate=fmean(trial.outcome is Outcome.SUCCESS for trial in group),
            pass_k=_pass_k(group),
            spl=fmean(trial.spl for trial in group),
            false_find_rate=fmean(trial.outcome is Outcome.FALSE_FIND for trial in group),
            mean_path_m=fmean(trial.path_m for trial in group),
            mean_sim_time_s=fmean(trial.sim_time_s for trial in group),
            mean_looks=fmean(trial.looks for trial in group),
            mean_model_calls=_model_mean(group, lambda use: use.search.model_calls),
            mean_input_tokens=_model_mean(group, lambda use: use.search.input_tokens),
            mean_output_tokens=_model_mean(group, lambda use: use.search.output_tokens),
            mean_cost_usd=_model_mean(group, lambda use: use.cost_usd),
        )
        for searcher, group in by_searcher.items()
    )
