from collections.abc import Iterable
from dataclasses import dataclass

from car_core.geometry import Pose2D


@dataclass(frozen=True, slots=True)
class Place:
    name: str
    pose: Pose2D


class UnknownPlaceError(LookupError):
    pass


def _normalise(name: str) -> str:
    return name.strip().casefold()


class PlaceRegistry:
    def __init__(self, places: Iterable[Place]) -> None:
        self._places: dict[str, Place] = {}
        for place in places:
            key = _normalise(place.name)
            if not key:
                msg = "A place name must not be empty."
                raise ValueError(msg)
            if key in self._places:
                msg = f"Two places have the same name: {key!r}."
                raise ValueError(msg)
            self._places[key] = place

    def get(self, name: str) -> Place:
        key = _normalise(name)
        if key not in self._places:
            raise UnknownPlaceError(key)
        return self._places[key]

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._places))

    def nearest(self, pose: Pose2D) -> tuple[Place, float] | None:
        best: tuple[Place, float] | None = None
        for place in self._places.values():
            distance = pose.distance_to(place.pose)
            if best is None or distance < best[1]:
                best = (place, distance)
        return best
