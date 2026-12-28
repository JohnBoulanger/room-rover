from collections.abc import Collection, Sequence
from dataclasses import dataclass
from enum import StrEnum

from car_agent import SearchResult
from car_core import Detection, House, Metres, Point2D
from car_sim import items_in_the_open

from car_evals.tasks import InView, is_in_view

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
    found: Detection | None
    model_use: ModelUse | None = None


def grade(  # noqa: PLR0913
    report: Report,
    target_kind: str,
    house: House,
    looked_from: Sequence[Point2D],
    in_view: InView = is_in_view,
    *,
    found_ids: Collection[str] | None = None,
) -> Outcome:
    if report.found is None:
        return Outcome.NOT_FOUND
    if report.found.kind != target_kind:
        return Outcome.FALSE_FIND
    car_saw_a_target_there = any(
        item.kind == target_kind
        and item.position.distance_to(report.found.position) <= FOUND_TOLERANCE
        and (
            any(in_view(house, eye, item) for eye in looked_from)
            if found_ids is None
            else item.id in found_ids
        )
        for item in items_in_the_open(house)
    )
    return Outcome.SUCCESS if car_saw_a_target_there else Outcome.FALSE_FIND
