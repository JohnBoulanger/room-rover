import itertools
import math
from pathlib import Path

import pytest
from car_core import House, Item, Opening, Point2D, Pose2D, Room
from car_sim import (
    DRIVE_SPACING_M,
    LOOK_TURN_DEG,
    NavGrid,
    box_footprint,
    has_clear_line,
    read_houses,
    shots_of_trail,
    views_of_trial,
)
from car_sim.camera_path import (
    CAR_BODY_HEIGHT_M,
    CHASE_ASPECT,
    CHASE_BACK_M,
    CHASE_EASE_M,
    CHASE_FOV_DEG,
    CHASE_HEIGHT_M,
    CHASE_MAX_PITCH_DEG,
    CHASE_MAX_TURN_DEG,
    ChaseCamera,
    chase_cameras,
    distances_along,
    obstacles_of,
    point_at,
    sees_the_car,
    yaw_at,
)

SAMPLE_FILE = Path(__file__).parent / "data" / "procthor_sample.jsonl"
HALL = Room(
    "hall", "Hallway", (Point2D(0.0, 0.0), Point2D(6.0, 0.0), Point2D(6.0, 2.0), Point2D(0.0, 2.0))
)
CLOSET = Room(
    "closet", "Closet", (Point2D(6.0, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 2.0), Point2D(6.0, 2.0))
)
HOUSE = House(
    rooms=(HALL, CLOSET),
    openings=(Opening("hall", "closet", Point2D(6.0, 0.5), Point2D(6.0, 1.5)),),
    items=(),
)
EAST = 0.0
NORTH = math.pi / 2


def angle_between(first: float, second: float) -> float:
    return abs(math.atan2(math.sin(first - second), math.cos(first - second)))


def test_the_car_faces_along_a_straight_drive() -> None:
    trail = [Point2D(0.5, 1.0), Point2D(1.5, 1.0), Point2D(2.5, 1.0)]
    shots = shots_of_trail(HOUSE, trail, [])
    assert [shot.along_m for shot in shots] == pytest.approx([n / 10 for n in range(21)])
    assert all(angle_between(shot.car.yaw, EAST) < 1e-9 for shot in shots)
    assert shots[-1].car == Pose2D(2.5, 1.0, 0.0)


def test_the_car_turns_smoothly_at_a_corner() -> None:
    trail = [Point2D(1.0, 0.25), Point2D(3.0, 0.25), Point2D(3.0, 1.75)]
    shots = shots_of_trail(HOUSE, trail, [])
    yaws = [shot.car.yaw for shot in shots]
    assert angle_between(yaws[0], EAST) < 1e-9
    assert angle_between(yaws[-1], NORTH) < 1e-9
    assert max(angle_between(a, b) for a, b in itertools.pairwise(yaws)) < math.radians(20)


def test_a_drive_shot_lies_on_the_trail_and_no_spacing_is_too_long() -> None:
    trail = [Point2D(0.5, 0.5), Point2D(0.75, 0.75), Point2D(0.75, 0.75), Point2D(2.0, 0.75)]
    along = distances_along(trail)
    shots = shots_of_trail(HOUSE, trail, [], spacing=0.3)
    steps = [b.along_m - a.along_m for a, b in itertools.pairwise(shots)]
    assert shots[0].along_m == 0.0
    assert shots[-1].along_m == pytest.approx(along[-1])
    assert max(steps) <= 0.3 + 1e-9
    middle = point_at(trail, along, along[1] + 0.1)
    assert (middle.x, middle.y) == pytest.approx((0.85, 0.75))


def test_a_trail_of_one_point_faces_east_and_gives_one_drive_shot() -> None:
    trail = [Point2D(1.0, 1.0)]
    shots = shots_of_trail(HOUSE, trail, [0])
    assert [shot.name for shot in shots][:2] == ["d00000", "l00000-000"]
    assert shots[0].car == Pose2D(1.0, 1.0, 0.0)


def test_at_the_tip_of_a_u_turn_the_car_faces_the_way_that_it_drives_next() -> None:
    trail = [Point2D(1.0, 1.0), Point2D(2.0, 1.0), Point2D(1.0, 1.0)]
    along = distances_along(trail)
    assert angle_between(yaw_at(trail, along, 0.9), EAST) < 1e-9
    assert angle_between(yaw_at(trail, along, 1.0), EAST + math.pi) < 1e-9


def test_a_look_turns_one_full_circle_from_the_drive_heading() -> None:
    trail = [Point2D(0.5, 1.0), Point2D(1.5, 1.0), Point2D(1.5, 1.75)]
    shots = shots_of_trail(HOUSE, trail, [1, 1])
    looks = [shot for shot in shots if shot.trail_index == 1]
    drive_there = min(
        (shot for shot in shots if shot.trail_index is None),
        key=lambda shot: abs(shot.along_m - 1.0),
    )
    assert [shot.turn_deg for shot in looks] == list(range(0, 360, LOOK_TURN_DEG))
    assert all(shot.car.x == 1.5 and shot.car.y == 1.0 for shot in looks)
    assert angle_between(looks[0].car.yaw, drive_there.car.yaw) < 1e-9
    assert angle_between(looks[6].car.yaw, looks[0].car.yaw + math.radians(90)) < 1e-9


def one_camera(house: House, car: Pose2D) -> ChaseCamera:
    return chase_cameras(house, [car])[0]


def car_in_view(camera: ChaseCamera, car: Pose2D) -> bool:
    dx, dy = car.x - camera.position.x, car.y - camera.position.y
    dz = CAR_BODY_HEIGHT_M - camera.height
    flat = math.hypot(dx, dy)
    if flat < 1e-9:
        return camera.pitch_deg >= CHASE_MAX_PITCH_DEG - CHASE_FOV_DEG / 2
    side = math.degrees(angle_between(math.atan2(dy, dx), camera.yaw))
    below = math.degrees(math.atan2(-dz, flat))
    half_width = math.degrees(math.atan(math.tan(math.radians(CHASE_FOV_DEG / 2)) * CHASE_ASPECT))
    return side < half_width and abs(below - camera.pitch_deg) < CHASE_FOV_DEG / 2


SOFA_CENTRE = Point2D(2.0, 1.0)
SOFA = Item(
    "Sofa|1",
    "Sofa",
    SOFA_CENTRE,
    0.45,
    "hall",
    footprint=box_footprint(SOFA_CENTRE, (0.8, 0.9, 1.6), 0.0),
)
FURNISHED = House(rooms=HOUSE.rooms, openings=HOUSE.openings, items=(SOFA,))


def test_the_chase_camera_stays_low_and_back_in_an_open_room() -> None:
    camera = one_camera(HOUSE, Pose2D(3.0, 1.0, EAST))
    assert camera.position == Point2D(3.0 - CHASE_BACK_M, 1.0)
    assert camera.height == CHASE_HEIGHT_M
    assert 15 < camera.pitch_deg < 30
    assert car_in_view(camera, Pose2D(3.0, 1.0, EAST))


def test_the_chase_camera_moves_in_front_of_a_wall() -> None:
    camera = one_camera(HOUSE, Pose2D(0.5, 1.0, EAST))
    assert has_clear_line(HOUSE, Point2D(0.5, 1.0), camera.position)
    assert camera.position.x >= 0.15


def test_the_chase_camera_follows_the_car_through_a_door() -> None:
    camera = one_camera(HOUSE, Pose2D(6.5, 1.0, EAST))
    assert camera.position == Point2D(6.5 - CHASE_BACK_M, 1.0)


def test_the_chase_camera_rises_above_a_sofa_behind_the_car() -> None:
    car = Pose2D(3.2, 1.0, EAST)
    camera = one_camera(FURNISHED, car)
    assert sees_the_car(camera, car, obstacles_of(FURNISHED))
    assert camera.height > CHASE_HEIGHT_M or camera.position.distance_to(SOFA_CENTRE) > 0.6


@pytest.mark.slow
def test_no_chase_camera_stands_behind_a_wall_in_the_sample_houses() -> None:
    checked = 0
    for house in read_houses(SAMPLE_FILE):
        for centre in NavGrid(house).centres()[::5]:
            for eighth in range(8):
                car = Pose2D(centre.x, centre.y, eighth * math.pi / 4)
                camera = one_camera(house, car)
                assert has_clear_line(house, centre, camera.position)
                assert car_in_view(camera, car)
                checked += 1
    assert checked > 1000


def test_the_chase_camera_swings_round_a_u_turn_in_small_steps() -> None:
    trail = [Point2D(1.0 + 0.25 * n, 0.6) for n in range(12)]
    trail += [Point2D(trail[-1].x, 1.4)] + [
        Point2D(trail[-1].x - 0.25 * n, 1.4) for n in range(1, 12)
    ]
    shots = shots_of_trail(HOUSE, trail, [])
    turns = [
        math.degrees(angle_between(before.chase.yaw, after.chase.yaw))
        for before, after in itertools.pairwise(shots)
    ]
    assert max(turns) <= CHASE_MAX_TURN_DEG + 1e-6
    assert angle_between(shots[-1].chase.yaw, math.pi) < math.radians(5)


def test_the_chase_camera_eases_in_and_out_when_nothing_is_in_the_way() -> None:
    trail = [Point2D(0.3 + 0.1 * n, 1.0) for n in range(40)]
    shots = shots_of_trail(HOUSE, trail, [])
    for before, after in itertools.pairwise(shots):
        moved = after.chase.position.distance_to(before.chase.position)
        assert moved <= 0.1 + CHASE_EASE_M + 1e-6
        assert abs(after.chase.height - before.chase.height) <= CHASE_EASE_M + 1e-6
    assert shots[-1].chase.position.distance_to(Point2D(trail[-1].x - CHASE_BACK_M, 1.0)) < 1e-6


def test_the_views_of_a_trial_name_each_image_once() -> None:
    trail = [Point2D(0.5, 1.0), Point2D(1.5, 1.0)]
    shots = shots_of_trail(HOUSE, trail, [0, 1])
    views = views_of_trial(2, 9, len(trail), shots, DRIVE_SPACING_M)
    images = [entry["image"] for entry in views["drive"]] + [
        shot["image"] for look in views["looks"] for shot in look["shots"]
    ]
    assert len(images) == len(set(images)) == len(shots)
    assert all(image.startswith("trial-2/") for image in images)
    assert [look["trail_index"] for look in views["looks"]] == [0, 1]
    assert views["house_index"] == 9
    assert views["trail_length"] == 2


def test_the_car_stays_in_the_chase_view_when_a_wall_pulls_the_camera_in() -> None:
    for start in [0.05 * n for n in range(1, 21)]:
        car = Pose2D(start, 1.0, EAST)
        assert car_in_view(one_camera(HOUSE, car), car), start


@pytest.mark.slow
def test_furniture_never_hides_the_car_from_the_chase_camera() -> None:
    obstacles = obstacles_of(FURNISHED)
    for centre in NavGrid(FURNISHED).centres():
        for eighth in range(8):
            car = Pose2D(centre.x, centre.y, eighth * math.pi / 4)
            camera = one_camera(FURNISHED, car)
            assert sees_the_car(camera, car, obstacles), (centre, eighth)
            assert car_in_view(camera, car), (centre, eighth)
