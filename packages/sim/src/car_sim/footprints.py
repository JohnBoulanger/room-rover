"""`car_sim/footprints.py` gives each floor item of a ProcTHOR house a footprint: the box of its
asset at rotation 0 from `car_sim/asset_sizes.json`, turned by its `rotation.y` around its
position. `perception/asset_sizes.py` made that file in AI2-THOR 5.0.0 with `SpawnAsset`
(decision 0043). The house record gives the centre of the box, not the bottom.
"""

import json
import math
from functools import cache
from importlib.resources import files

from car_core import Metres, Point2D

CAR_TOP_M: Metres = 0.33
CAR_CLEARANCE_M: Metres = 0.15

type Size = tuple[Metres, Metres, Metres]


@cache
def asset_sizes() -> dict[str, Size]:
    text = files("car_sim").joinpath("asset_sizes.json").read_text(encoding="utf-8")
    sizes: dict[str, list[float]] = json.loads(text)["sizes"]
    return {asset_id: (size[0], size[1], size[2]) for asset_id, size in sizes.items()}


def box_footprint(centre: Point2D, size: Size, turn_deg: float) -> tuple[Point2D, ...]:
    turn = math.radians(turn_deg)
    cos, sin = math.cos(turn), math.sin(turn)
    half_x, half_z = size[0] / 2, size[2] / 2
    return tuple(
        Point2D(centre.x + x * cos + z * sin, centre.y - x * sin + z * cos)
        for x, z in ((-half_x, -half_z), (half_x, -half_z), (half_x, half_z), (-half_x, half_z))
    )


def footprint_of(
    asset_id: str, centre: Point2D, centre_height: Metres, turn_deg: float
) -> tuple[Point2D, ...]:
    size = asset_sizes().get(asset_id)
    if size is None or centre_height - size[1] / 2 >= CAR_TOP_M:
        return ()
    return box_footprint(centre, size, turn_deg)


def _distance_to_edge(point: Point2D, start: Point2D, end: Point2D) -> Metres:
    dx, dy = end.x - start.x, end.y - start.y
    length_squared = dx * dx + dy * dy
    along = ((point.x - start.x) * dx + (point.y - start.y) * dy) / length_squared
    along = min(1.0, max(0.0, along))
    return point.distance_to(Point2D(start.x + along * dx, start.y + along * dy))


def _is_inside(point: Point2D, corners: tuple[Point2D, ...]) -> bool:
    sides = [
        (end.x - start.x) * (point.y - start.y) - (end.y - start.y) * (point.x - start.x)
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
    ]
    return all(side >= 0 for side in sides) or all(side <= 0 for side in sides)


def distance_to_footprint(point: Point2D, corners: tuple[Point2D, ...]) -> Metres:
    if _is_inside(point, corners):
        return 0.0
    return min(
        _distance_to_edge(point, start, end)
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
    )
