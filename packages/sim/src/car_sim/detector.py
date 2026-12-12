"""The OWLv2 detector of decision 0035 in the house world (decision 0046). It replaces the 1.5 m
rule for small objects: a held item whose kind is not a furniture kind. A look returns such an
object, when it is not shut in and no wall is on the line, with the chance of its distance band.
The distance is on the floor plan, from the centre of the cell of the car to the centre of the
object. The chances are the "found" column of decision 0035 for a camera 1 m above the floor,
measured with the threshold at which 5% of the pairs of one look and one kind have a false
detection. `FIND_CHANCES` holds, for each band, its upper end and that share.

The draw for an object depends only on the seed, the object, and the cell of the car. So a
second look from the same cell gives the same answer. A phantom, a target that is not there, is
drawn again for each look with `P_PHANTOM`, as in decision 0031.
"""

import math
import random
from dataclasses import dataclass

from car_core import FURNITURE_KINDS, Item, Metres

from car_sim.faults import P_PHANTOM
from car_sim.nav_grid import Cell

FIND_CHANCES: tuple[tuple[Metres, float], ...] = (
    (1.0, 0.33),
    (1.5, 0.35),
    (2.0, 0.32),
    (3.0, 0.25),
    (5.0, 0.18),
    (8.0, 0.12),
    (math.inf, 0.08),
)


def find_chance(distance: Metres) -> float:
    return next(chance for upper, chance in FIND_CHANCES if distance < upper)


def is_small_object(item: Item) -> bool:
    return item.holder_id is not None and item.kind not in FURNITURE_KINDS


@dataclass(frozen=True, slots=True)
class Detector:
    seed: str
    p_phantom: float = P_PHANTOM

    def __post_init__(self) -> None:
        if not 0 <= self.p_phantom <= 1:
            msg = f"The probability p_phantom must be from 0 to 1, got {self.p_phantom}."
            raise ValueError(msg)

    def finds(self, item: Item, cell: Cell, distance: Metres) -> bool:
        draw = random.Random(f"{self.seed} {item.id} {cell[0]} {cell[1]}").random()
        return draw < find_chance(distance)
