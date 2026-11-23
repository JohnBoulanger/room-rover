from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from car_agent import SearchResult
from car_core import House, Metres, Point2D
from car_sim import items_in_the_open

from car_evals.tasks import is_in_view

FOUND_TOLERANCE: Metres = 0.5


class Outcome(StrEnum):
    SUCCESS = "success"
    FALSE_FIND = "false_find"
    NOT_FOUND = "not_found"


@dataclass(frozen=True, slots=True)
class ModelUse:
    search: SearchResult
    cost_usd: float


@dataclass(frozen=True, slots=True)
class Report:
    found_at: Point2D | None
    model_use: ModelUse | None = None


def grade(
    report: Report, target_kind: str, house: House, looked_from: Sequence[Point2D]
) -> Outcome:
    if report.found_at is None:
        return Outcome.NOT_FOUND
    car_saw_a_target_there = any(
        item.kind == target_kind
        and item.position.distance_to(report.found_at) <= FOUND_TOLERANCE
        and any(is_in_view(house, eye, item) for eye in looked_from)
        for item in items_in_the_open(house)
    )
    return Outcome.SUCCESS if car_saw_a_target_there else Outcome.FALSE_FIND
