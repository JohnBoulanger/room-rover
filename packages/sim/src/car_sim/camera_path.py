import bisect
import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, TypedDict

from car_core import House, Metres, Point2D, Pose2D

from car_sim.sight import has_clear_line

VIEWS_FORMAT = 1
CAR_CAMERA_HEIGHT_M: Metres = 0.3
CAMERA_FOV_DEG = 67.0
CHASE_FOV_DEG = 50.0
DRIVE_SPACING_M: Metres = 0.1
LOOK_TURN_DEG = 15
HEADING_CHORD_M: Metres = 0.6
CHASE_BACK_M: Metres = 0.8
CHASE_HEIGHT_M: Metres = 1.3
CHASE_PULL_IN_M: Metres = 0.05
CHASE_WALL_MARGIN_M: Metres = 0.15
CHASE_AIM_HEIGHT_M: Metres = 0.15
CHASE_AIM_AHEAD_M: Metres = 0.6
CHASE_MAX_PITCH_DEG = 80.0


class DriveView(TypedDict):
    along_m: Metres
    image: str


class LookShot(TypedDict):
    turn_deg: int
    image: str


class LookView(TypedDict):
    trail_index: int
    shots: list[LookShot]


class TrialViews(TypedDict):
    trial: int
    house_index: int
    trail_length: int
    spacing_m: Metres
    drive: list[DriveView]
    looks: list[LookView]


class ViewsFile(TypedDict):
    views_format: int
    width: int
    height: int
    fov_deg: float
    chase_fov_deg: float
    car_camera_height_m: Metres
    chase_height_m: Metres
    trials: list[TrialViews]


@dataclass(frozen=True, slots=True)
class ChaseCamera:
    position: Point2D
    pitch_deg: float


@dataclass(frozen=True, slots=True)
class Shot:
    name: str
    car: Pose2D
    chase: ChaseCamera
    along_m: Metres
    trail_index: int | None
    turn_deg: int


def distances_along(trail: Sequence[Point2D]) -> list[Metres]:
    along = [0.0]
    for before, after in itertools.pairwise(trail):
        along.append(along[-1] + before.distance_to(after))
    return along


def point_at(trail: Sequence[Point2D], along: Sequence[Metres], distance: Metres) -> Point2D:
    clamped = min(max(distance, 0.0), along[-1])
    index = min(bisect.bisect_right(along, clamped), len(trail) - 1)
    start, end = trail[index - 1] if index > 0 else trail[0], trail[index]
    span = along[index] - along[index - 1] if index > 0 else 0.0
    share = (clamped - along[index - 1]) / span if span > 0 else 1.0
    return Point2D(start.x + (end.x - start.x) * share, start.y + (end.y - start.y) * share)


def direction(start: Point2D, end: Point2D) -> float | None:
    if start.distance_to(end) == 0:
        return None
    return math.atan2(end.y - start.y, end.x - start.x)


def yaw_at(trail: Sequence[Point2D], along: Sequence[Metres], distance: Metres) -> float:
    half = HEADING_CHORD_M / 2
    behind = point_at(trail, along, distance - half)
    here = point_at(trail, along, distance)
    ahead = point_at(trail, along, distance + half)
    for start, end in ((behind, ahead), (here, ahead), (behind, here)):
        yaw = direction(start, end)
        if yaw is not None:
            return yaw
    return 0.0


def chase_camera(house: House, car: Pose2D) -> ChaseCamera:
    centre = Point2D(car.x, car.y)
    back = CHASE_BACK_M
    while back > 0:
        reach = back + CHASE_WALL_MARGIN_M
        beyond = Point2D(car.x - reach * math.cos(car.yaw), car.y - reach * math.sin(car.yaw))
        if has_clear_line(house, centre, beyond):
            break
        back = round(back - CHASE_PULL_IN_M, 6)
    back = max(back, 0.0)
    position = Point2D(car.x - back * math.cos(car.yaw), car.y - back * math.sin(car.yaw))
    drop = CHASE_HEIGHT_M - CHASE_AIM_HEIGHT_M
    ahead = CHASE_AIM_AHEAD_M * back / CHASE_BACK_M
    pitch = math.degrees(math.atan2(drop, back + ahead))
    return ChaseCamera(position, min(pitch, CHASE_MAX_PITCH_DEG))


def drive_distances(total: Metres, spacing: Metres) -> list[Metres]:
    count = math.ceil(total / spacing - 1e-9)
    return [round(min(number * spacing, total), 6) for number in range(count + 1)]


def shots_of_trail(
    house: House,
    trail: Sequence[Point2D],
    look_indices: Sequence[int],
    spacing: Metres = DRIVE_SPACING_M,
    turn_deg: int = LOOK_TURN_DEG,
) -> list[Shot]:
    along = distances_along(trail)

    def shot(name: str, distance: Metres, index: int | None, turn: int) -> Shot:
        place = point_at(trail, along, distance) if index is None else trail[index]
        yaw = yaw_at(trail, along, distance) + math.radians(turn)
        car = Pose2D(place.x, place.y, math.atan2(math.sin(yaw), math.cos(yaw)))
        return Shot(name, car, chase_camera(house, car), distance, index, turn)

    drives = [
        shot(f"d{number:05d}", distance, None, 0)
        for number, distance in enumerate(drive_distances(along[-1], spacing))
    ]
    looks = [
        shot(f"l{index:05d}-{turn:03d}", along[index], index, turn)
        for index in sorted(set(look_indices))
        for turn in range(0, 360, turn_deg)
    ]
    return drives + looks


def views_of_trial(
    trial: int, house_index: int, trail_length: int, shots: Sequence[Shot], spacing: Metres
) -> TrialViews:
    folder = f"trial-{trial}"
    looks: dict[int, list[LookShot]] = {}
    for shot in shots:
        if shot.trail_index is not None:
            entry = LookShot(turn_deg=shot.turn_deg, image=f"{folder}/{shot.name}")
            looks.setdefault(shot.trail_index, []).append(entry)
    return TrialViews(
        trial=trial,
        house_index=house_index,
        trail_length=trail_length,
        spacing_m=spacing,
        drive=[
            DriveView(along_m=shot.along_m, image=f"{folder}/{shot.name}")
            for shot in shots
            if shot.trail_index is None
        ],
        looks=[LookView(trail_index=index, shots=entries) for index, entries in looks.items()],
    )


def shots_of_replay_trial(
    house: House,
    trial: Mapping[str, Any],
    spacing: Metres = DRIVE_SPACING_M,
    turn_deg: int = LOOK_TURN_DEG,
) -> list[Shot]:
    trail = [Point2D(float(x), float(y)) for x, y in trial["trail"]]
    looks = [int(step["trail_index"]) for step in trial["steps"] if step["action"] == "look"]
    return shots_of_trail(house, trail, looks, spacing, turn_deg)


def views_file(
    trials: Sequence[TrialViews], width: int, height: int, car_height: Metres
) -> ViewsFile:
    return ViewsFile(
        views_format=VIEWS_FORMAT,
        width=width,
        height=height,
        fov_deg=CAMERA_FOV_DEG,
        chase_fov_deg=CHASE_FOV_DEG,
        car_camera_height_m=car_height,
        chase_height_m=CHASE_HEIGHT_M,
        trials=list(trials),
    )
