"""A tool raises `ValueError` for a failure that the model can correct, such as an unknown name.
Strands Agents sends the text of the error to the model as a tool result with the status
`error`, and the search continues.
"""

from collections import Counter
from dataclasses import dataclass

from car_core import Car, Detection, House, NavStatus, Point2D, Pose2D
from strands import tool  # pyright: ignore[reportUnknownVariableType]

from car_agent.names import PlaceNames, name_key
from car_agent.prompt import room_points, where_the_car_is

NAV_TIMEOUT_S = 600.0
ENDED = "Recorded. The search has ended."
LOOKS_TO_REPORT = 2

_DRIVE_TEXT = {
    NavStatus.ARRIVED: "Arrived at {place}.",
    NavStatus.BLOCKED: (
        "The car could not reach {place}. Something blocks the way, and it can be gone on a "
        "second try."
    ),
    NavStatus.TIMED_OUT: "The car did not reach {place} in time and stopped on the way.",
}


@dataclass(frozen=True, slots=True)
class Found:
    thing: Detection


@dataclass(frozen=True, slots=True)
class GaveUp:
    reason: str


type Outcome = Found | GaveUp | None


class EndTools:
    def __init__(self, names: PlaceNames) -> None:
        self._names = names
        self._looks: Counter[Detection] = Counter()
        self.outcome: Outcome = None

    def _check_searching(self) -> None:
        if self.outcome is not None:
            msg = "The search has ended."
            raise ValueError(msg)

    def _count_look(self, detections: tuple[Detection, ...]) -> None:
        self._looks.update(set(detections))

    @tool
    def report_found(self, name: str) -> str:
        """Report that the car found the object, and end the search.

        A look can miss a thing or show a thing that is not there. So call it only when two looks
        returned the object.

        Args:
            name: The name of the thing as the look gave it, such as Laptop_1.
        """
        self._check_searching()
        thing = self._names.thing(name)
        if thing is None or thing not in self._looks:
            msg = f"No look returned {name!r}. Report only a thing that a look returned."
            raise ValueError(msg)
        if self._looks[thing] < LOOKS_TO_REPORT:
            msg = (
                f"Only one look returned {self._names.name(thing.kind, thing.position)}. A look "
                "can show a thing that is not there. Look again, and report it only when a second "
                "look also returns it."
            )
            raise ValueError(msg)
        self.outcome = Found(thing)
        return ENDED

    @tool
    def give_up(self, reason: str) -> str:
        """End the search without the object.

        Call it only when you have looked at every reasonable place and the object is not there.

        Args:
            reason: One sentence that says why the search stops.
        """
        self._check_searching()
        self.outcome = GaveUp(reason)
        return ENDED


class SearchTools(EndTools):
    def __init__(self, car: Car, house: House, names: PlaceNames) -> None:
        super().__init__(names)
        self._car = car
        self._house = house
        self._rooms = room_points(house)

    def _place(self, place: str) -> Point2D | None:
        thing = self._names.thing(place)
        if thing is not None:
            return thing.position
        rooms = {name_key(name): point for name, point in self._rooms.items()}
        return rooms.get(name_key(place))

    @tool
    def go_to(self, place: str) -> str:
        """Drive the car to a named place and stop next to it.

        Use it to reach a room or a piece of furniture before you look there. The result says if
        the car arrived, where the car is now, and how long the drive took.

        Args:
            place: The name of a room or a place, exactly as the first message or a look gave it,
                such as Kitchen_1 or Sofa_1.
        """
        self._check_searching()
        goal = self._place(place)
        if goal is None:
            known = [*self._rooms, *self._names.names()]
            msg = f"No place has the name {place!r}. Known places: {', '.join(known)}."
            raise ValueError(msg)
        result = self._car.go_to(Pose2D(goal.x, goal.y), timeout_s=NAV_TIMEOUT_S)
        here = Point2D(result.final_pose.x, result.final_pose.y)
        return (
            f"{_DRIVE_TEXT[result.status].format(place=place.strip())} "
            f"{where_the_car_is(self._house, here)} The drive took {result.duration_s:.0f} s."
        )

    @tool
    def look_around(self) -> str:
        """Turn the car one full circle and list the things that it sees.

        Use it after each drive. The car sees each thing on the floor of the room that it is in,
        such as the furniture, and the small things within about 1.5 m that no wall hides. The
        result gives the name of each thing, such as Laptop_1. Use these names with go_to and
        report_found.
        """
        self._check_searching()
        detections = self._car.look_around()
        self._count_look(detections)
        seen = [self._names.name(detection.kind, detection.position) for detection in detections]
        if not seen:
            return "The car sees nothing here."
        things = "thing" if len(seen) == 1 else "things"
        return f"The car sees {len(seen)} {things}: {', '.join(seen)}."
