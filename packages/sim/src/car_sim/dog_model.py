"""`car_sim/dog_model.py` holds the drawn dog: 16 ellipsoids in metres, `x` forward, `y` to the
left, `z` up, with the feet at `z` 0. `dog_faces()` gives 960 faces.
"""

import math
from dataclasses import dataclass

from car_core import Metres

type Vector = tuple[float, float, float]
type Colour = tuple[int, int, int]

WHITE: Colour = (238, 232, 222)
CHESTNUT: Colour = (150, 72, 32)
DARK: Colour = (28, 22, 20)
AROUND = 10
RINGS = 6


@dataclass(frozen=True, slots=True)
class Part:
    centre: Vector
    radii: Vector
    colour: Colour
    tilt_deg: float = 0.0


@dataclass(frozen=True, slots=True)
class Face:
    corners: tuple[Vector, ...]
    normal: Vector
    colour: Colour


CAVALIER: tuple[Part, ...] = (
    Part((0.0, 0.0, 0.22), (0.2, 0.1, 0.09), WHITE),
    Part((-0.05, 0.0, 0.265), (0.13, 0.104, 0.06), CHESTNUT),
    Part((0.15, 0.0, 0.21), (0.08, 0.085, 0.09), WHITE),
    Part((0.12, 0.055, 0.085), (0.03, 0.028, 0.09), WHITE),
    Part((0.12, -0.055, 0.085), (0.03, 0.028, 0.09), WHITE),
    Part((-0.13, 0.055, 0.085), (0.032, 0.03, 0.09), WHITE),
    Part((-0.13, -0.055, 0.085), (0.032, 0.03, 0.09), WHITE),
    Part((-0.22, 0.0, 0.29), (0.08, 0.03, 0.035), CHESTNUT, -35.0),
    Part((0.24, 0.0, 0.33), (0.075, 0.07, 0.068), CHESTNUT),
    Part((0.285, 0.0, 0.34), (0.05, 0.026, 0.06), WHITE),
    Part((0.315, 0.0, 0.305), (0.05, 0.042, 0.033), WHITE),
    Part((0.362, 0.0, 0.315), (0.014, 0.016, 0.012), DARK),
    Part((0.3, 0.033, 0.345), (0.012, 0.012, 0.012), DARK),
    Part((0.3, -0.033, 0.345), (0.012, 0.012, 0.012), DARK),
    Part((0.225, 0.075, 0.265), (0.04, 0.02, 0.09), CHESTNUT, 10.0),
    Part((0.225, -0.075, 0.265), (0.04, 0.02, 0.09), CHESTNUT, 10.0),
)


def _tilted(vector: Vector, tilt_deg: float) -> Vector:
    tilt = math.radians(tilt_deg)
    forward, left, up = vector
    return (
        forward * math.cos(tilt) - up * math.sin(tilt),
        left,
        forward * math.sin(tilt) + up * math.cos(tilt),
    )


def _point(part: Part, around: int, ring: int) -> Vector:
    turn = 2 * math.pi * around / AROUND
    height = math.pi * ring / RINGS - math.pi / 2
    local = (
        part.radii[0] * math.cos(height) * math.cos(turn),
        part.radii[1] * math.cos(height) * math.sin(turn),
        part.radii[2] * math.sin(height),
    )
    offset = _tilted(local, part.tilt_deg)
    return (part.centre[0] + offset[0], part.centre[1] + offset[1], part.centre[2] + offset[2])


def _faces_of(part: Part) -> list[Face]:
    faces: list[Face] = []
    for ring in range(RINGS):
        for around in range(AROUND):
            corners = (
                _point(part, around, ring),
                _point(part, around + 1, ring),
                _point(part, around + 1, ring + 1),
                _point(part, around, ring + 1),
            )
            middle = tuple(sum(corner[axis] for corner in corners) / 4 for axis in range(3))
            normal = (
                middle[0] - part.centre[0],
                middle[1] - part.centre[1],
                middle[2] - part.centre[2],
            )
            faces.append(Face(corners, normal, part.colour))
    return faces


def dog_faces(parts: tuple[Part, ...] = CAVALIER) -> list[Face]:
    return [face for part in parts for face in _faces_of(part)]


def dog_size(parts: tuple[Part, ...] = CAVALIER) -> tuple[Metres, Metres, Metres]:
    corners = [corner for face in dog_faces(parts) for corner in face.corners]

    def span(axis: int) -> Metres:
        return max(corner[axis] for corner in corners) - min(corner[axis] for corner in corners)

    return span(0), span(1), span(2)
