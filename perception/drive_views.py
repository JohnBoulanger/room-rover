import argparse
import gzip
import itertools
import json
import math
import sys
import time
from collections.abc import Iterator, Sequence
from itertools import islice
from pathlib import Path
from typing import Any

import numpy as np
from ai2thor.controller import Controller
from ai2thor.server import Event
from car_core import House, Point2D, Pose2D
from car_sim import (
    CAMERA_FOV_DEG,
    CAR_CAMERA_HEIGHT_M,
    CHASE_FOV_DEG,
    CHASE_HEIGHT_M,
    DRIVE_SPACING_M,
    LOOK_TURN_DEG,
    Shot,
    TrialViews,
    has_clear_line,
    load_house,
    shots_of_replay_trial,
    views_file,
    views_of_trial,
)
from PIL import Image, ImageDraw
from render_views import AWAY, wait_for_display

JPEG_QUALITY = 85
CAR_CAMERA = 0
CHASE_CAMERA = 1
DEPTH_SLACK_M = 0.04
MOSTLY_HIDDEN = 0.5
NEAR_PLANE_M = 0.05
REPLAY_FORMAT = 3
CAR_COLOUR = np.array([47, 107, 255])
SHADE = {"top": 1.0, "side": 0.78, "back": 0.66, "front": 0.42}

type Record = dict[str, Any]
type Vector = tuple[float, float, float]

CAR_BOXES: tuple[tuple[Vector, Vector], ...] = (
    ((-0.17, -0.13, 0.03), (0.17, 0.13, 0.17)),
    ((0.09, -0.025, 0.17), (0.14, 0.025, CAR_CAMERA_HEIGHT_M - 0.02)),
    ((0.08, -0.05, CAR_CAMERA_HEIGHT_M - 0.02), (0.16, 0.05, CAR_CAMERA_HEIGHT_M + 0.03)),
)
BOX_FACES: tuple[tuple[str, Vector, tuple[int, int, int, int]], ...] = (
    ("top", (0, 0, 1), (1, 5, 7, 3)),
    ("front", (1, 0, 0), (4, 6, 7, 5)),
    ("back", (-1, 0, 0), (0, 2, 3, 1)),
    ("side", (0, 1, 0), (2, 6, 7, 3)),
    ("side", (0, -1, 0), (0, 1, 5, 4)),
)


def thor_yaw(yaw: float) -> float:
    return round((90.0 - math.degrees(yaw)) % 360.0, 3)


def camera_axes(yaw_deg: float, pitch_deg: float) -> tuple[Vector, Vector, Vector]:
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    forward = (math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    right = (math.cos(yaw), 0.0, -math.sin(yaw))
    up = (math.sin(yaw) * math.sin(pitch), math.cos(pitch), math.cos(yaw) * math.sin(pitch))
    return right, up, forward


def dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unity(point: Point2D, height: float) -> Vector:
    return (point.x, height, point.y)


def car_corner(car: Pose2D, local: Vector) -> Vector:
    forward, left, up = local
    cos, sin = math.cos(car.yaw), math.sin(car.yaw)
    return (car.x + forward * cos - left * sin, up, car.y + forward * sin + left * cos)


def box_corners(car: Pose2D, low: Vector, high: Vector) -> list[Vector]:
    return [
        car_corner(car, (f, side, h))
        for f in (low[0], high[0])
        for side in (low[1], high[1])
        for h in (low[2], high[2])
    ]


def world_normal(car: Pose2D, local: Vector) -> Vector:
    end = car_corner(car, local)
    start = car_corner(car, (0.0, 0.0, 0.0))
    return (end[0] - start[0], end[1] - start[1], end[2] - start[2])


def draw_car(pixels: np.ndarray, depth: np.ndarray, shot: Shot) -> tuple[np.ndarray, float]:
    car = shot.car
    eye = unity(shot.chase.position, CHASE_HEIGHT_M)
    height, width = depth.shape
    focal = (height / 2) / math.tan(math.radians(CHASE_FOV_DEG) / 2)
    right, up, forward = camera_axes(thor_yaw(car.yaw), shot.chase.pitch_deg)
    faces: list[tuple[float, str, list[tuple[float, float]]]] = []
    for low, high in CAR_BOXES:
        corners = box_corners(car, low, high)
        for shade, normal, order in BOX_FACES:
            centre = tuple(sum(corners[i][axis] for i in order) / 4 for axis in range(3))
            to_eye = (eye[0] - centre[0], eye[1] - centre[1], eye[2] - centre[2])
            if dot(world_normal(car, normal), to_eye) <= 0:
                continue
            offsets = [tuple(c - e for c, e in zip(corners[i], eye, strict=True)) for i in order]
            depths = [dot(offset, forward) for offset in offsets]
            if min(depths) <= NEAR_PLANE_M:
                continue
            outline = [
                (width / 2 + focal * dot(o, right) / d, height / 2 - focal * dot(o, up) / d)
                for o, d in zip(offsets, depths, strict=True)
            ]
            faces.append((sum(depths) / 4, shade, outline))
    drawn = pixels.copy()
    outline_pixels = shown_pixels = 0
    for face_depth, shade, outline in sorted(faces, reverse=True):
        mask = Image.new("L", (width, height))
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        inside = (np.asarray(mask) > 0) & (depth > face_depth - DEPTH_SLACK_M)
        drawn[inside] = (CAR_COLOUR * SHADE[shade]).astype(np.uint8)
        outline_pixels += int((np.asarray(mask) > 0).sum())
        shown_pixels += int(inside.sum())
    return drawn, shown_pixels / outline_pixels if outline_pixels else 0.0


def read_lines(path: Path) -> Iterator[str]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        yield from file


def house_record(path: Path, index: int) -> Record:
    line = next(islice(read_lines(path), index, None), None)
    if line is None:
        sys.exit(f"{path} has no house number {index}.")
    return json.loads(line)


def check_trail(house: House, trial: Record, number: int) -> None:
    trail = [Point2D(x, y) for x, y in trial["trail"]]
    joined = all(has_clear_line(house, a, b) for a, b in itertools.pairwise(trail))
    if not all(house.room_at(point) is not None for point in trail) or not joined:
        sys.exit(
            f"The trail of row {number} leaves the rooms of house {trial['house_index']}. "
            "Give the house file that the run used."
        )


def add_cameras(controller: Controller, car_height: float) -> None:
    for height, fov in ((car_height, CAMERA_FOV_DEG), (CHASE_HEIGHT_M, CHASE_FOV_DEG)):
        controller.step(
            action="AddThirdPartyCamera",
            position={"x": 0.0, "y": height, "z": 0.0},
            rotation={"x": 0.0, "y": 0.0, "z": 0.0},
            fieldOfView=fov,
        )
    controller.step(action="Teleport", position=AWAY, forceAction=True)


def render_shot(controller: Controller, shot: Shot, car_height: float) -> Event:
    yaw = thor_yaw(shot.car.yaw)
    controller.step(
        action="UpdateThirdPartyCamera",
        thirdPartyCameraId=CAR_CAMERA,
        position={"x": shot.car.x, "y": car_height, "z": shot.car.y},
        rotation={"x": 0.0, "y": yaw, "z": 0.0},
        renderImage=False,
    )
    return controller.step(
        action="UpdateThirdPartyCamera",
        thirdPartyCameraId=CHASE_CAMERA,
        position={"x": shot.chase.position.x, "y": CHASE_HEIGHT_M, "z": shot.chase.position.y},
        rotation={"x": shot.chase.pitch_deg, "y": yaw, "z": 0.0},
        renderImage=True,
    )


def save_shot(event: Event, shot: Shot, folder: Path) -> float:
    chase, shown = draw_car(
        event.third_party_camera_frames[CHASE_CAMERA],
        event.third_party_depth_frames[CHASE_CAMERA],
        shot,
    )
    car_view = event.third_party_camera_frames[CAR_CAMERA]
    Image.fromarray(car_view).save(folder / f"{shot.name}.car.jpg", quality=JPEG_QUALITY)
    Image.fromarray(chase).save(folder / f"{shot.name}.chase.jpg", quality=JPEG_QUALITY)
    return shown


def render_trial(
    record: Record, house: House, trial: Record, number: int, args: argparse.Namespace
) -> TrialViews:
    shots = shots_of_replay_trial(house, trial, args.spacing, args.turn)[: args.max_shots]
    folder = args.out / f"trial-{number}"
    folder.mkdir(parents=True, exist_ok=True)
    controller = Controller(
        scene=record,
        width=args.width,
        height=args.height,
        fieldOfView=CAMERA_FOV_DEG,
        renderDepthImage=True,
    )
    try:
        add_cameras(controller, args.car_height)
        started = time.monotonic()
        hidden = 0
        for done, shot in enumerate(shots, start=1):
            shown = save_shot(render_shot(controller, shot, args.car_height), shot, folder)
            hidden += shown < MOSTLY_HIDDEN
            if done % 100 == 0 or done == len(shots):
                rate = done / (time.monotonic() - started)
                sys.stdout.write(
                    f"row {number}: {done} of {len(shots)} shots, {rate:.2f} shots/s, "
                    f"car mostly hidden in {hidden} chase frames\n"
                )
                sys.stdout.flush()
    finally:
        controller.stop()
    return views_of_trial(number, trial["house_index"], len(trial["trail"]), shots, args.spacing)


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Drive the trail of each row of a replay file (format 3) again in AI2-THOR, "
        "and save the view of the car camera and of a chase camera behind the car at each shot."
    )
    parser.add_argument("house_file", type=Path, help="the ProcTHOR house file that the run used")
    parser.add_argument("replay_file", type=Path, help="a replay file of format 3")
    parser.add_argument("--out", type=Path, required=True, help="a new folder for the views")
    parser.add_argument("--trial", type=int, action="append", help="a row number; default all")
    parser.add_argument("--size", default="640x360", help="width x height of each frame")
    parser.add_argument("--spacing", type=float, default=DRIVE_SPACING_M, help="metres per shot")
    parser.add_argument("--turn", type=int, default=LOOK_TURN_DEG, help="degrees per look shot")
    parser.add_argument("--car-height", type=float, default=CAR_CAMERA_HEIGHT_M)
    parser.add_argument("--max-shots", type=int, default=None, help="for a short test")
    args = parser.parse_args(argv)
    args.width, args.height = (int(part) for part in args.size.split("x"))
    return args


def main(argv: Sequence[str]) -> None:
    args = parse_args(argv)
    replay = json.loads(args.replay_file.read_text(encoding="utf-8"))
    if replay.get("replay_format") != REPLAY_FORMAT:
        sys.exit(f"{args.replay_file} is not a replay file of format 3.")
    numbers = args.trial or list(range(len(replay["trials"])))
    if (args.out / "views.json").exists():
        sys.exit(f"{args.out} already holds views. Give a new folder.")
    wait_for_display()
    trials: list[TrialViews] = []
    for number in numbers:
        trial = replay["trials"][number]
        record = house_record(args.house_file, trial["house_index"])
        house = load_house(record)
        check_trail(house, trial, number)
        trials.append(render_trial(record, house, trial, number, args))
    views = views_file(trials, args.width, args.height, args.car_height)
    (args.out / "views.json").write_text(json.dumps(views), encoding="utf-8")
    sys.stdout.write(f"Wrote {args.out / 'views.json'}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
