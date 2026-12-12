"""`car_sim/camera_path.py` turns a trail into camera shots for the rendered replay (decision
0042). A drive shot is taken each 0.1 m along the trail, from 0 to the end. The car at a
distance `s` faces from the trail point 0.3 m behind to the point 0.3 m ahead. When those two
points are the same, as at the tip of a U-turn, it faces from `s` to the point ahead, then from
the point behind to `s`, then along +x. The yaw of a `Pose2D` there follows the ROS convention
of `car_core.geometry`. AI2-THOR measures its yaw in degrees clockwise from +z, so
`perception/drive_views.py` gives AI2-THOR `90 - degrees(yaw)`. A look gets 24 shots, from the
drive heading at that point and then each 15 degrees. The chase camera of decision 0044 stands
1.0 m behind the car at 0.75 m, aims at a point 0.15 m above the floor and 0.6 m ahead of the
car (scaled by its distance back over 1.0 m), and its pitch is at most 80 degrees. Its heading
moves 30% of the way to the car heading at each shot, at most 20 degrees. When a wall is within
0.15 m beyond it, or a footprint box (up to two times the item `height`, plus 0.05 m) is in the
line to the car body at 0.15 m, it takes the first clear place of the swings 0, 30, -30, 60, -60
degrees, each with the distances 1.0, 0.8, 0.6, 0.4 m, each with the heights 0.75, 1.0, 1.3 m,
or else stands above the car at 1.3 m. Its distance and height move at most 0.05 m and its swing
at most 6 degrees for each shot, unless that place is not clear.
"""

import bisect
import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, TypedDict

from car_core import House, Item, Metres, Point2D, Pose2D

from car_sim.footprints import distance_to_footprint
from car_sim.sight import has_clear_line

VIEWS_FORMAT = 1
CAR_CAMERA_HEIGHT_M: Metres = 0.3
CAMERA_FOV_DEG = 67.0
CHASE_FOV_DEG = 42.0
CHASE_ASPECT = 16 / 9
DRIVE_SPACING_M: Metres = 0.1
LOOK_TURN_DEG = 15
HEADING_CHORD_M: Metres = 0.6
CHASE_BACK_M: Metres = 1.0
CHASE_HEIGHT_M: Metres = 0.75
CHASE_BACKS_M: tuple[Metres, ...] = (1.0, 0.8, 0.6, 0.4)
CHASE_HEIGHTS_M: tuple[Metres, ...] = (0.75, 1.0, 1.3)
CHASE_SWINGS_DEG: tuple[float, ...] = (0.0, 30.0, -30.0, 60.0, -60.0)
CHASE_WALL_MARGIN_M: Metres = 0.15
CHASE_AIM_HEIGHT_M: Metres = 0.15
CHASE_AIM_AHEAD_M: Metres = 0.6
CHASE_MAX_PITCH_DEG = 80.0
CHASE_LAG = 0.3
CHASE_MAX_TURN_DEG = 20.0
CHASE_EASE_M: Metres = 0.05
CHASE_EASE_SWING_DEG = 6.0
CAR_BODY_HEIGHT_M: Metres = 0.15
SIGHT_STEP_M: Metres = 0.05
SIGHT_SKIP_M: Metres = 0.1
TOP_MARGIN_M: Metres = 0.05
NEAR_ITEMS_M: Metres = 2.5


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
    height: Metres
    yaw: float
    pitch_deg: float


@dataclass(frozen=True, slots=True)
class ChasePlace:
    back: Metres
    height: Metres
    swing_deg: float


DEFAULT_PLACE = ChasePlace(CHASE_BACK_M, CHASE_HEIGHT_M, 0.0)
ABOVE_THE_CAR = ChasePlace(0.0, CHASE_HEIGHTS_M[-1], 0.0)
PLACES = tuple(
    ChasePlace(back, height, swing)
    for swing in CHASE_SWINGS_DEG
    for back in CHASE_BACKS_M
    for height in CHASE_HEIGHTS_M
)


@dataclass(frozen=True, slots=True)
class Obstacle:
    footprint: tuple[Point2D, ...]
    top: Metres
    centre: Point2D
    reach: Metres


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


def wrap(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def chase_camera(car: Pose2D, heading: float, place: ChasePlace = DEFAULT_PLACE) -> ChaseCamera:
    view = wrap(heading + math.radians(place.swing_deg))
    position = Point2D(car.x - place.back * math.cos(view), car.y - place.back * math.sin(view))
    ahead = CHASE_AIM_AHEAD_M * place.back / CHASE_BACK_M
    drop = place.height - CHASE_AIM_HEIGHT_M
    pitch = min(math.degrees(math.atan2(drop, place.back + ahead)), CHASE_MAX_PITCH_DEG)
    return ChaseCamera(position, place.height, view, pitch)


def obstacles_of(house: House) -> list[Obstacle]:
    def obstacle(item: Item) -> Obstacle:
        reach = max(item.position.distance_to(corner) for corner in item.footprint)
        return Obstacle(item.footprint, 2 * item.height, item.position, reach)

    return [obstacle(item) for item in house.items if item.footprint]


def sees_the_car(camera: ChaseCamera, car: Pose2D, obstacles: Sequence[Obstacle]) -> bool:
    centre = Point2D(car.x, car.y)
    run = camera.position.distance_to(centre)
    steps = max(1, math.ceil(run / SIGHT_STEP_M))
    for step in range(steps + 1):
        share = step / steps
        point = Point2D(
            camera.position.x + (car.x - camera.position.x) * share,
            camera.position.y + (car.y - camera.position.y) * share,
        )
        if point.distance_to(centre) < SIGHT_SKIP_M:
            break
        height = camera.height + (CAR_BODY_HEIGHT_M - camera.height) * share
        for obstacle in obstacles:
            above = height >= obstacle.top + TOP_MARGIN_M
            if not above and distance_to_footprint(point, obstacle.footprint) == 0:
                return False
    return True


def is_clear(
    house: House, car: Pose2D, camera: ChaseCamera, place: ChasePlace, obstacles: Sequence[Obstacle]
) -> bool:
    if place.back > 0:
        reach = place.back + CHASE_WALL_MARGIN_M
        beyond = Point2D(car.x - reach * math.cos(camera.yaw), car.y - reach * math.sin(camera.yaw))
        if not has_clear_line(house, Point2D(car.x, car.y), beyond):
            return False
    return sees_the_car(camera, car, obstacles)


def near(car: Pose2D, obstacles: Sequence[Obstacle]) -> list[Obstacle]:
    here = Point2D(car.x, car.y)
    return [o for o in obstacles if here.distance_to(o.centre) - o.reach < NEAR_ITEMS_M]


def best_place(
    house: House, car: Pose2D, heading: float, obstacles: Sequence[Obstacle]
) -> ChasePlace:
    return next(
        (
            place
            for place in PLACES
            if is_clear(house, car, chase_camera(car, heading, place), place, obstacles)
        ),
        ABOVE_THE_CAR,
    )


def toward(now: float, goal: float, most: float) -> float:
    return now + max(-most, min(most, goal - now))


def chase_cameras(house: House, cars: Sequence[Pose2D]) -> list[ChaseCamera]:
    obstacles = obstacles_of(house)
    cameras: list[ChaseCamera] = []
    heading = cars[0].yaw if cars else 0.0
    place = DEFAULT_PLACE
    for car in cars:
        gap = wrap(car.yaw - heading)
        most = math.radians(CHASE_MAX_TURN_DEG)
        heading = wrap(heading + max(-most, min(most, gap * CHASE_LAG)))
        close = near(car, obstacles)
        goal = best_place(house, car, heading, close)
        eased = ChasePlace(
            toward(place.back, goal.back, CHASE_EASE_M),
            toward(place.height, goal.height, CHASE_EASE_M),
            toward(place.swing_deg, goal.swing_deg, CHASE_EASE_SWING_DEG),
        )
        camera = chase_camera(car, heading, eased)
        if is_clear(house, car, camera, eased, close):
            place = eased
        else:
            place = goal
            camera = chase_camera(car, heading, goal)
        cameras.append(camera)
    return cameras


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

    def pose(distance: Metres, index: int | None, turn: int) -> Pose2D:
        place = point_at(trail, along, distance) if index is None else trail[index]
        yaw = yaw_at(trail, along, distance) + math.radians(turn)
        return Pose2D(place.x, place.y, wrap(yaw))

    plan: list[tuple[Metres, int, str, int | None, int]] = [
        (distance, 0, f"d{number:05d}", None, 0)
        for number, distance in enumerate(drive_distances(along[-1], spacing))
    ]
    plan += [
        (along[index], 1, f"l{index:05d}-{turn:03d}", index, turn)
        for index in sorted(set(look_indices))
        for turn in range(0, 360, turn_deg)
    ]
    plan.sort(key=lambda entry: (entry[0], entry[1], entry[3] or 0, entry[4]))
    cars = [pose(distance, index, turn) for distance, _, _, index, turn in plan]
    shots = [
        Shot(name, car, camera, distance, index, turn)
        for (distance, _, name, index, turn), car, camera in zip(
            plan, cars, chase_cameras(house, cars), strict=True
        )
    ]
    return [shot for shot in shots if shot.trail_index is None] + [
        shot for shot in shots if shot.trail_index is not None
    ]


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
