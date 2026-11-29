from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace

from car_core import FURNITURE_KINDS, Car, Detection, House, NavStatus, Point2D, Pose2D, Sighting
from strands import tool  # pyright: ignore[reportUnknownVariableType]
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_agent.names import PlaceNames, name_key
from car_agent.prompt import RATING_PROMPT, first_message, room_points
from car_agent.search import DEFAULT_LIMITS, SearchResult, Stop, run_model
from car_agent.tools import LOOKS_TO_REPORT, NAV_TIMEOUT_S

FLOOR = 0.5
K_M = 1.0
CLOSE_LOOK_M = 1.5
LOWEST_RATING = 0
HIGHEST_RATING = 10
DRIVE_TRIES = 2
LOOKS_IN_ONE_PLACE = 3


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
    def __init__(self, names: Iterable[str]) -> None:
        self._names = {name_key(name): name for name in names}
        self.ratings: dict[str, int] | None = None

    @tool
    def give_ratings(self, ratings: dict[str, int]) -> str:
        """Give each piece of furniture, or each room when the furniture is not known, a rating.

        The rating says how likely the object is on the piece or next to it, or in the room.

        Args:
            ratings: The name of each piece of furniture or room, exactly as the first message
                gives it, with a whole number from 0 (the object is never there) to 10 (the object
                is almost surely there), such as {"Sofa_1": 7, "Bed_1": 2} or {"Kitchen_1": 8}.
                A name that you leave out gets 0.
        """
        given: dict[str, int] = {}
        for name, rating in ratings.items():
            known = self._names.get(name_key(name))
            if known is None:
                msg = (
                    f"Nothing to rate has the name {name!r}. "
                    f"Names to rate: {', '.join(self._names.values())}."
                )
                raise ValueError(msg)
            if not LOWEST_RATING <= rating <= HIGHEST_RATING:
                msg = f"The rating of {name} must be a whole number from 0 to 10, got {rating}."
                raise ValueError(msg)
            given[known] = rating
        self.ratings = given
        return "Recorded. The car now searches by the ratings and the distances."


def _here(car: Car) -> Point2D:
    pose = car.pose()
    return Point2D(pose.x, pose.y)


class Planner:
    def __init__(
        self, car: Car, target_kind: str, *, floor: float, k_m: float, trust_close_looks: bool
    ) -> None:
        self._car = car
        self._target_kind = target_kind
        self._floor = floor
        self._k_m = k_m
        self._trust_close_looks = trust_close_looks
        self._checked: set[Detection] = set()

    def _mark_close_things(self, seen: Sequence[Detection]) -> None:
        if not self._trust_close_looks:
            return
        here = _here(self._car)
        self._checked.update(
            thing for thing in seen if here.distance_to(thing.position) <= CLOSE_LOOK_M
        )

    def _drive_and_look(self, goal: Point2D) -> tuple[Detection, ...]:
        for _ in range(DRIVE_TRIES):
            result = self._car.go_to(Pose2D(goal.x, goal.y), timeout_s=NAV_TIMEOUT_S)
            if result.status is NavStatus.ARRIVED:
                break
        return self._car.look_around()

    def _confirmed_target(self, seen: Sequence[Detection]) -> Detection | None:
        looks = Counter(thing for thing in dict.fromkeys(seen) if thing.kind == self._target_kind)
        if not looks:
            return None
        for _ in range(LOOKS_IN_ONE_PLACE - 1):
            seen_again = self._car.look_around()
            looks.update(
                thing for thing in dict.fromkeys(seen_again) if thing.kind == self._target_kind
            )
            thing, count = looks.most_common(1)[0]
            if count >= LOOKS_TO_REPORT:
                return thing
        return None

    def check_sightings(self, sightings: Sequence[Sighting]) -> Detection | None:
        seen = self._car.look_around()
        unvisited = [sighting.position for sighting in sightings]
        while (target := self._confirmed_target(seen)) is None:
            self._mark_close_things(seen)
            if not unvisited:
                return None
            goal = min(unvisited, key=_here(self._car).distance_to)
            unvisited.remove(goal)
            seen = self._drive_and_look(goal)
        return target

    def check_places(
        self,
        places: Mapping[str, Detection],
        ratings: Mapping[str, int],
        seen: Sequence[Detection] = (),
    ) -> Detection | None:
        while (target := self._confirmed_target(seen)) is None:
            self._mark_close_things(seen)
            unchecked = {
                name: thing.position for name, thing in places.items() if thing not in self._checked
            }
            place = next_place(
                unchecked, ratings, _here(self._car), floor=self._floor, k_m=self._k_m
            )
            if place is None:
                return None
            self._checked.add(places[place])
            seen = self._drive_and_look(places[place].position)
        return target

    def check_rooms(self, house: House, ratings: Mapping[str, int]) -> Detection | None:
        names = PlaceNames()
        unvisited = room_points(house)
        while (
            room_name := next_place(
                unvisited, ratings, _here(self._car), floor=self._floor, k_m=self._k_m
            )
        ) is not None:
            room_point = unvisited.pop(room_name)
            seen = self._drive_and_look(room_point)
            room = house.room_at(room_point)
            furniture = {
                names.name(thing.kind, thing.position): thing
                for thing in seen
                if thing.kind in FURNITURE_KINDS and house.room_at(thing.position) == room
            }
            target = self.check_places(furniture, {}, seen)
            if target is not None:
                return target
        return None

    def check_house(
        self, house: House, furniture: Mapping[str, Detection], ratings: Mapping[str, int]
    ) -> Detection | None:
        if furniture:
            return self.check_places(furniture, ratings)
        return self.check_rooms(house, ratings)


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
    memory: Sequence[Sighting] = (),
) -> SearchResult:
    names = PlaceNames()
    prompt = first_message(house, target_kind, _here(car), names)
    furniture = {
        names.name(item.kind, item.position): Detection(item.kind, item.position)
        for item in house.items
    }
    rating = RatingTool(furniture or room_points(house))
    result = run_model(
        model,
        [rating.give_ratings],
        RATING_PROMPT,
        prompt,
        ended=lambda: rating.ratings is not None,
        limits=limits,
        on_message=on_message,
    )
    if rating.ratings is None:
        return result
    planner = Planner(car, target_kind, floor=floor, k_m=k_m, trust_close_looks=True)
    found = planner.check_sightings(
        [sighting for sighting in memory if sighting.kind == target_kind]
    )
    if found is None:
        found = planner.check_house(house, furniture, rating.ratings)
    if found is None:
        planner = Planner(car, target_kind, floor=floor, k_m=k_m, trust_close_looks=False)
        found = planner.check_house(house, furniture, rating.ratings)
    return replace(result, found=found, stop=Stop.GAVE_UP if found is None else Stop.FOUND)
