from collections import Counter

from car_core import Detection, Point2D


def name_key(name: str) -> str:
    return name.strip().casefold()


class PlaceNames:
    def __init__(self) -> None:
        self._names: dict[Detection, str] = {}
        self._things: dict[str, Detection] = {}
        self._counts: Counter[str] = Counter()

    def name(self, kind: str, position: Point2D) -> str:
        thing = Detection(kind, position)
        if thing not in self._names:
            self._counts[kind] += 1
            name = f"{kind}_{self._counts[kind]}"
            self._names[thing] = name
            self._things[name_key(name)] = thing
        return self._names[thing]

    def thing(self, name: str) -> Detection | None:
        return self._things.get(name_key(name))

    def names(self) -> tuple[str, ...]:
        return tuple(self._names.values())
