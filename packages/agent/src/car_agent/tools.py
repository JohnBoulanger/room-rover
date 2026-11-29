from dataclasses import dataclass

from car_core import Car, Detection, House, NavStatus, Point2D, Pose2D
from strands import tool  # pyright: ignore[reportUnknownVariableType]

from car_agent.names import PlaceNames
from car_agent.prompt import where_the_car_is

NAV_TIMEOUT_S = 600.0
NEAREST_LISTED = 8
ENDED = "Recorded. The search has ended."

_DRIVE_TEXT = {
    NavStatus.ARRIVED: "Arrived at {place}.",
    NavStatus.BLOCKED: "The car cannot reach {place}: no free path goes there.",
    NavStatus.TIMED_OUT: "The car did not reach {place} in time and stopped on the way.",
}


@dataclass(frozen=True, slots=True)
class Found:
    thing: Detection


@dataclass(frozen=True, slots=True)
class GaveUp:
    reason: str


type Outcome = Found | GaveUp | None


class SearchTools:
    def __init__(self, car: Car, house: House, names: PlaceNames) -> None:
        self._car = car
        self._house = house
        self._names = names
        self._seen: set[Detection] = set()
        self.outcome: Outcome = None

    def _check_searching(self) -> None:
        if self.outcome is not None:
            msg = "The search has ended."
            raise ValueError(msg)

    @tool
    def go_to(self, place: str) -> str:
        """Drive the car to a named place and stop next to it.

        Use it to reach a piece of furniture before you look there. The result says if the car
        arrived, where the car is now, and how long the drive took.

        Args:
            place: The name of a place, exactly as the first message or a look gave it, such as
                Sofa_1.
        """
        self._check_searching()
        goal = self._names.thing(place)
        if goal is None:
            msg = (
                f"No place has the name {place!r}. Known places: {', '.join(self._names.names())}."
            )
            raise ValueError(msg)
        result = self._car.go_to(Pose2D(goal.position.x, goal.position.y), timeout_s=NAV_TIMEOUT_S)
        here = Point2D(result.final_pose.x, result.final_pose.y)
        return (
            f"{_DRIVE_TEXT[result.status].format(place=place.strip())} "
            f"{where_the_car_is(self._house, here)} The drive took {result.duration_s:.0f} s."
        )

    @tool
    def look_around(self) -> str:
        """Turn the car one full circle and list the things that it sees.

        Use it after each drive. The car sees things within about 1.5 m that no wall hides. The
        result gives the name of each thing, such as Laptop_1. Use these names with go_to and
        report_found. Then it lists the nearest furniture that no look has returned yet, with the
        straight-line distance from the car.
        """
        self._check_searching()
        detections = self._car.look_around()
        self._seen.update(detections)
        seen = [self._names.name(detection.kind, detection.position) for detection in detections]
        if seen:
            things = "thing" if len(seen) == 1 else "things"
            sees = f"The car sees {len(seen)} {things}: {', '.join(seen)}."
        else:
            sees = "The car sees nothing here."
        return f"{sees} {self._nearest_unreturned_furniture()}"

    def _nearest_unreturned_furniture(self) -> str:
        pose = self._car.pose()
        here = Point2D(pose.x, pose.y)
        left = [
            item
            for item in self._house.items
            if Detection(item.kind, item.position) not in self._seen
        ]
        if not left:
            return "Each piece of furniture has been returned by a look."
        nearest = sorted(left, key=lambda item: here.distance_to(item.position))[:NEAREST_LISTED]
        listed = ", ".join(
            f"{self._names.name(item.kind, item.position)} {here.distance_to(item.position):.1f} m"
            for item in nearest
        )
        return f"Nearest furniture that no look has returned yet: {listed}."

    @tool
    def report_found(self, name: str) -> str:
        """Report that the car found the object, and end the search.

        Call it as soon as a look returns the object. Report only a thing that a look returned.

        Args:
            name: The name of the thing as the look gave it, such as Laptop_1.
        """
        self._check_searching()
        thing = self._names.thing(name)
        if thing is None or thing not in self._seen:
            msg = f"No look returned {name!r}. Report only a thing that a look returned."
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
