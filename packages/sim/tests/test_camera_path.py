import itertools
import math
from pathlib import Path

import pytest
from car_core import House, Opening, Point2D, Pose2D, Room
from car_sim import (
    DRIVE_SPACING_M,
    LOOK_TURN_DEG,
    NavGrid,
    has_clear_line,
    read_houses,
    shots_of_trail,
    views_of_trial,
)
from car_sim.camera_path import (
    CHASE_AIM_HEIGHT_M,
    CHASE_BACK_M,
    CHASE_FOV_DEG,
    CHASE_HEIGHT_M,
    CHASE_MAX_PITCH_DEG,
    chase_camera,
    distances_along,
    point_at,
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


def test_the_chase_camera_stays_back_in_an_open_room() -> None:
    camera = chase_camera(HOUSE, Pose2D(3.0, 1.0, EAST))
    assert camera.position == Point2D(3.0 - CHASE_BACK_M, 1.0)
    assert 35 < camera.pitch_deg < 45


def test_the_chase_camera_moves_in_front_of_a_wall() -> None:
    camera = chase_camera(HOUSE, Pose2D(0.5, 1.0, EAST))
    assert 0.0 < 0.5 - camera.position.x < 0.5
    assert camera.position.x - 0.15 >= 0.0


def test_the_chase_camera_follows_the_car_through_a_door() -> None:
    camera = chase_camera(HOUSE, Pose2D(6.5, 1.0, EAST))
    assert camera.position == Point2D(6.5 - CHASE_BACK_M, 1.0)


def test_the_chase_camera_looks_down_when_no_room_is_behind_the_car() -> None:
    camera = chase_camera(HOUSE, Pose2D(6.5, 0.2, EAST))
    assert camera.position.distance_to(Point2D(6.5, 0.2)) < 0.5
    assert camera.pitch_deg <= CHASE_MAX_PITCH_DEG


def test_no_chase_camera_stands_behind_a_wall_in_the_sample_houses() -> None:
    checked = 0
    for house in read_houses(SAMPLE_FILE):
        for centre in NavGrid(house).centres()[::5]:
            for eighth in range(8):
                camera = chase_camera(house, Pose2D(centre.x, centre.y, eighth * math.pi / 4))
                assert has_clear_line(house, centre, camera.position)
                checked += 1
    assert checked > 1000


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
        camera = chase_camera(HOUSE, Pose2D(start, 1.0, EAST))
        back = start - camera.position.x
        below = math.degrees(math.atan2(CHASE_HEIGHT_M - CHASE_AIM_HEIGHT_M, back))
        assert below - camera.pitch_deg < CHASE_FOV_DEG / 2, start
