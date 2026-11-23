from collections import Counter

from car_core import Point2D


def _key(name: str) -> str:
    return name.strip().casefold()


class PlaceNames:
    def __init__(self) -> None:
        self._names: dict[tuple[str, Point2D], str] = {}
        self._positions: dict[str, Point2D] = {}
        self._counts: Counter[str] = Counter()

    def name(self, kind: str, position: Point2D) -> str:
        if (kind, position) not in self._names:
            self._counts[kind] += 1
            name = f"{kind}_{self._counts[kind]}"
            self._names[kind, position] = name
            self._positions[_key(name)] = position
        return self._names[kind, position]

    def position(self, name: str) -> Point2D | None:
        return self._positions.get(_key(name))

    def names(self) -> tuple[str, ...]:
        return tuple(self._names.values())
