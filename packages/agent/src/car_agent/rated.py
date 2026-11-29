from collections.abc import Callable, Mapping

from car_core import Car, Detection, House, Point2D, Pose2D
from strands import tool  # pyright: ignore[reportUnknownVariableType]
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_agent.names import PlaceNames
from car_agent.prompt import RATING_PROMPT, first_message
from car_agent.search import (
    DEFAULT_LIMITS,
    SearchResult,
    Stop,
    make_agent,
    run_agent,
    search_result,
)
from car_agent.tools import NAV_TIMEOUT_S

FLOOR = 0.5
K_M = 1.0
CLOSE_LOOK_M = 1.5
LOWEST_RATING = 0
HIGHEST_RATING = 10


def next_place(
    unchecked: Mapping[str, Point2D],
    ratings: Mapping[str, int],
    here: Point2D,
    *,
    floor: float = FLOOR,
    k_m: float = K_M,
) -> str | None:
    def value(name: str) -> tuple[float, float]:
        distance = here.distance_to(unchecked[name])
        return (ratings.get(name, 0) + floor) / (distance + k_m), -distance

    return max(unchecked, key=value, default=None)


class RatingTool:
    def __init__(self, names: PlaceNames) -> None:
        self._names = names
        self.ratings: dict[str, int] | None = None

    @tool
    def give_ratings(self, ratings: dict[str, int]) -> str:
        """Give each piece of furniture a rating: how likely the object is on it or next to it.

        Args:
            ratings: The name of each piece of furniture, exactly as the first message gives it,
                with a whole number from 0 (the object is never there) to 10 (the object is almost
                surely there), such as {"Sofa_1": 7, "Bed_1": 2}. A piece that you leave out
                gets 0.
        """
        given: dict[str, int] = {}
        for name, rating in ratings.items():
            thing = self._names.thing(name)
            if thing is None:
                msg = (
                    f"No furniture has the name {name!r}. "
                    f"Known furniture: {', '.join(self._names.names())}."
                )
                raise ValueError(msg)
            if not LOWEST_RATING <= rating <= HIGHEST_RATING:
                msg = f"The rating of {name} must be a whole number from 0 to 10, got {rating}."
                raise ValueError(msg)
            given[self._names.name(thing.kind, thing.position)] = rating
        self.ratings = given
        return "Recorded. The car now searches by the ratings and the distances."


def _drive_by_ratings(  # noqa: PLR0913
    car: Car,
    target_kind: str,
    furniture: Mapping[str, Detection],
    ratings: Mapping[str, int],
    *,
    floor: float,
    k_m: float,
) -> Detection | None:
    unchecked = {name: thing.position for name, thing in furniture.items()}
    while True:
        seen = car.look_around()
        target = next((thing for thing in seen if thing.kind == target_kind), None)
        if target is not None:
            return target
        pose = car.pose()
        here = Point2D(pose.x, pose.y)
        unchecked = {
            name: position
            for name, position in unchecked.items()
            if furniture[name] not in seen or here.distance_to(position) > CLOSE_LOOK_M
        }
        place = next_place(unchecked, ratings, here, floor=floor, k_m=k_m)
        if place is None:
            return None
        goal = unchecked.pop(place)
        car.go_to(Pose2D(goal.x, goal.y), timeout_s=NAV_TIMEOUT_S)


def rated_search(  # noqa: PLR0913
    car: Car,
    house: House,
    target_kind: str,
    model: Model,
    *,
    limits: Limits = DEFAULT_LIMITS,
    on_message: Callable[[Message], None] | None = None,
    floor: float = FLOOR,
    k_m: float = K_M,
) -> SearchResult:
    names = PlaceNames()
    pose = car.pose()
    prompt = first_message(house, target_kind, Point2D(pose.x, pose.y), names)
    furniture = {
        names.name(item.kind, item.position): Detection(item.kind, item.position)
        for item in house.items
    }
    rating = RatingTool(names)
    agent = make_agent(
        model, [rating.give_ratings], RATING_PROMPT, lambda: rating.ratings is not None, on_message
    )
    stop, error = run_agent(agent, prompt, limits)
    found = None
    if rating.ratings is not None:
        found = _drive_by_ratings(car, target_kind, furniture, rating.ratings, floor=floor, k_m=k_m)
        stop = Stop.GAVE_UP if found is None else Stop.FOUND
    return search_result(agent, found, stop, error)
