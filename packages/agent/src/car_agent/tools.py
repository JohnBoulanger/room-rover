from dataclasses import dataclass
from typing import Literal, TypedDict

from car_core import Localizer, Navigator, NavStatus, PlaceRegistry, Speaker, UnknownPlaceError

type GoToStatus = Literal["arrived", "blocked", "timed_out", "unknown_place"]

_STATUS_NAMES: dict[NavStatus, GoToStatus] = {
    NavStatus.ARRIVED: "arrived",
    NavStatus.BLOCKED: "blocked",
    NavStatus.TIMED_OUT: "timed_out",
}


@dataclass(frozen=True, slots=True)
class Robot:
    navigator: Navigator
    localizer: Localizer
    speaker: Speaker
    places: PlaceRegistry


class GoToResult(TypedDict):
    ok: bool
    status: GoToStatus
    place: str
    duration_s: float
    known_places: list[str]


class PositionResult(TypedDict):
    x: float
    y: float
    yaw: float
    nearest_place: str | None
    distance_m: float | None


class SayResult(TypedDict):
    ok: bool
    error: str | None


class RobotTools:
    # Expected failures return a result that the model can act on. They do not raise.
    def __init__(self, robot: Robot, *, nav_timeout_s: float = 120.0) -> None:
        self._robot = robot
        self._nav_timeout_s = nav_timeout_s

    def go_to(self, place: str) -> GoToResult:
        known_places = list(self._robot.places.names())
        try:
            target = self._robot.places.get(place)
        except UnknownPlaceError:
            return GoToResult(
                ok=False,
                status="unknown_place",
                place=place,
                duration_s=0.0,
                known_places=known_places,
            )

        result = self._robot.navigator.go_to(target.pose, timeout_s=self._nav_timeout_s)
        return GoToResult(
            ok=result.status is NavStatus.ARRIVED,
            status=_STATUS_NAMES[result.status],
            place=target.name,
            duration_s=result.duration_s,
            known_places=known_places,
        )

    def get_position(self) -> PositionResult:
        pose = self._robot.localizer.pose()
        nearest = self._robot.places.nearest(pose)
        if nearest is None:
            nearest_place = None
            distance_m = None
        else:
            nearest_place = nearest[0].name
            distance_m = round(nearest[1], 2)
        return PositionResult(
            x=round(pose.x, 2),
            y=round(pose.y, 2),
            yaw=round(pose.yaw, 2),
            nearest_place=nearest_place,
            distance_m=distance_m,
        )

    def say(self, text: str) -> SayResult:
        stripped = text.strip()
        if not stripped:
            return SayResult(ok=False, error="text is empty")
        self._robot.speaker.say(stripped)
        return SayResult(ok=True, error=None)
