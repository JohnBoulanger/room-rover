from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence

from car_core import FURNITURE_KINDS, Car, Detection, House, NavStatus, Point2D, Pose2D, Sighting
from strands import tool  # pyright: ignore[reportUnknownVariableType]
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_agent.names import PlaceNames, name_key
from car_agent.prompt import RATING_PROMPT, first_message, room_points
from car_agent.search import (
    DEFAULT_LIMITS,
    SearchResult,
    Stop,
    make_agent,
    run_agent,
    search_result,
)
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


def _drive_and_look(car: Car, goal: Point2D) -> tuple[Detection, ...]:
    for _ in range(DRIVE_TRIES):
        result = car.go_to(Pose2D(goal.x, goal.y), timeout_s=NAV_TIMEOUT_S)
        if result.status is NavStatus.ARRIVED:
            break
    return car.look_around()


def _confirmed_target(car: Car, seen: Sequence[Detection], target_kind: str) -> Detection | None:
    looks = Counter(thing for thing in set(seen) if thing.kind == target_kind)
    if not looks:
        return None
    for _ in range(LOOKS_IN_ONE_PLACE - 1):
        looks.update(thing for thing in set(car.look_around()) if thing.kind == target_kind)
        thing, count = looks.most_common(1)[0]
        if count >= LOOKS_TO_REPORT:
            return thing
    return None


def _check_sightings(
    car: Car, target_kind: str, sightings: Sequence[Sighting], *, checked: set[Detection]
) -> Detection | None:
    seen = car.look_around()
    unvisited = [sighting.position for sighting in sightings]
    while (target := _confirmed_target(car, seen, target_kind)) is None:
        here = _here(car)
        checked.update(thing for thing in seen if here.distance_to(thing.position) <= CLOSE_LOOK_M)
        if not unvisited:
            return None
        goal = min(unvisited, key=here.distance_to)
        unvisited.remove(goal)
        seen = _drive_and_look(car, goal)
    return target


def _check_places(  # noqa: PLR0913
    car: Car,
    target_kind: str,
    places: Mapping[str, Detection],
    ratings: Mapping[str, int],
    *,
    seen: Sequence[Detection],
    checked: set[Detection],
    floor: float,
    k_m: float,
) -> Detection | None:
    while (target := _confirmed_target(car, seen, target_kind)) is None:
        here = _here(car)
        checked.update(thing for thing in seen if here.distance_to(thing.position) <= CLOSE_LOOK_M)
        positions = {name: thing.position for name, thing in places.items() if thing not in checked}
        place = next_place(positions, ratings, here, floor=floor, k_m=k_m)
        if place is None:
            return None
        checked.add(places[place])
        seen = _drive_and_look(car, places[place].position)
    return target


def _check_rooms(  # noqa: PLR0913
    car: Car,
    house: House,
    target_kind: str,
    names: PlaceNames,
    ratings: Mapping[str, int],
    *,
    checked: set[Detection],
    floor: float,
    k_m: float,
) -> Detection | None:
    unvisited = room_points(house)
    while (
        room_name := next_place(unvisited, ratings, _here(car), floor=floor, k_m=k_m)
    ) is not None:
        room_point = unvisited.pop(room_name)
        seen = _drive_and_look(car, room_point)
        room = house.room_at(room_point)
        furniture = {
            names.name(thing.kind, thing.position): thing
            for thing in seen
            if thing.kind in FURNITURE_KINDS and house.room_at(thing.position) == room
        }
        target = _check_places(
            car, target_kind, furniture, {}, seen=seen, checked=checked, floor=floor, k_m=k_m
        )
        if target is not None:
            return target
    return None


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
    agent = make_agent(
        model, [rating.give_ratings], RATING_PROMPT, lambda: rating.ratings is not None, on_message
    )
    stop, error = run_agent(agent, prompt, limits)
    found = None
    if rating.ratings is not None:
        checked: set[Detection] = set()
        sightings = [sighting for sighting in memory if sighting.kind == target_kind]
        found = _check_sightings(car, target_kind, sightings, checked=checked)
        if found is None and furniture:
            found = _check_places(
                car,
                target_kind,
                furniture,
                rating.ratings,
                seen=(),
                checked=checked,
                floor=floor,
                k_m=k_m,
            )
        elif found is None:
            found = _check_rooms(
                car,
                house,
                target_kind,
                names,
                rating.ratings,
                checked=checked,
                floor=floor,
                k_m=k_m,
            )
        stop = Stop.GAVE_UP if found is None else Stop.FOUND
    return search_result(agent, found, stop, error)
