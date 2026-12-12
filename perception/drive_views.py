"""Writes a folder with `views.json` (format 1) and, for each row, `trial-<n>/<shot>.car.jpg` and
`<shot>.chase.jpg`. A drive shot is named `d<number>`, and a look shot `l<trail index>-<turn in
degrees>`. `views.json` lists for each row the house number, the trail length, the distance
along the trail of each drive shot, and the turn of each look shot. The app shows the drive shot
nearest to the distance that the car has driven, and during a look the look shot nearest to 360
degrees times the share of the look that has passed.
"""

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
    asset_sizes,
    dog_faces,
    has_clear_line,
    load_house,
    shots_of_replay_trial,
    views_file,
    views_of_trial,
)
from drawing import Vector, View, WorldFace, draw_faces, in_world, placed, turned
from PIL import Image
from render_views import AWAY, wait_for_display

JPEG_QUALITY = 85
CAR_CAMERA = 0
CHASE_CAMERA = 1
MOSTLY_HIDDEN = 0.5
REPLAY_FORMAT = 3
DOG_KIND = "Dog"
SAME_PLACE_M = 0.01
CAR_COLOUR = (47, 107, 255)
SHADE = {"top": 1.0, "side": 0.78, "back": 0.66, "front": 0.42}

type Record = dict[str, Any]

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
DOG_FACES = dog_faces()


def thor_yaw(yaw: float) -> float:
    return round((90.0 - math.degrees(yaw)) % 360.0, 3)


def unity(point: Point2D, height: float) -> Vector:
    return (point.x, height, point.y)


def box_corners(car: Pose2D, low: Vector, high: Vector) -> list[Vector]:
    return [
        in_world(car, (f, side, h))
        for f in (low[0], high[0])
        for side in (low[1], high[1])
        for h in (low[2], high[2])
    ]


def car_faces(car: Pose2D) -> list[WorldFace]:
    faces: list[WorldFace] = []
    for low, high in CAR_BOXES:
        corners = box_corners(car, low, high)
        for shade, normal, order in BOX_FACES:
            colour = tuple(round(channel * SHADE[shade]) for channel in CAR_COLOUR)
            faces.append(
                WorldFace(
                    tuple(corners[index] for index in order),
                    turned(car, normal),
                    (colour[0], colour[1], colour[2]),
                    counted=True,
                )
            )
    return faces


def dog_poses(record: Record, trial: Record) -> list[Pose2D]:
    places = [
        Point2D(float(x), float(y))
        for find in trial["finds"]
        if find["target_kind"] == DOG_KIND
        for x, y in find["targets"]
    ]
    poses: list[Pose2D] = []
    for place in places:
        table = next(
            raw
            for raw in record["objects"]
            if math.hypot(raw["position"]["x"] - place.x, raw["position"]["z"] - place.y)
            < SAME_PLACE_M
        )
        turn = math.radians(table.get("rotation", {"y": 0.0})["y"])
        size = asset_sizes().get(table.get("assetId", ""), (1.0, 1.0, 0.0))
        yaw = -turn if size[0] >= size[2] else math.pi / 2 - turn
        poses.append(Pose2D(place.x, place.y, yaw))
    return poses


def chase_view(shot: Shot) -> View:
    eye = unity(shot.chase.position, shot.chase.height)
    return View(eye, thor_yaw(shot.chase.yaw), shot.chase.pitch_deg, CHASE_FOV_DEG)


def car_view(shot: Shot, car_height: float) -> View:
    eye = unity(Point2D(shot.car.x, shot.car.y), car_height)
    return View(eye, thor_yaw(shot.car.yaw), 0.0, CAMERA_FOV_DEG)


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
        position={"x": shot.chase.position.x, "y": shot.chase.height, "z": shot.chase.position.y},
        rotation={"x": shot.chase.pitch_deg, "y": thor_yaw(shot.chase.yaw), "z": 0.0},
        renderImage=True,
    )


def save_shot(
    event: Event,
    shot: Shot,
    folder: Path,
    dogs: Sequence[WorldFace],
    car_height: float,
) -> float:
    chase, shown = draw_faces(
        event.third_party_camera_frames[CHASE_CAMERA],
        event.third_party_depth_frames[CHASE_CAMERA],
        chase_view(shot),
        [*dogs, *car_faces(shot.car)],
    )
    car_camera, _ = draw_faces(
        event.third_party_camera_frames[CAR_CAMERA],
        event.third_party_depth_frames[CAR_CAMERA],
        car_view(shot, car_height),
        dogs,
    )
    Image.fromarray(car_camera).save(folder / f"{shot.name}.car.jpg", quality=JPEG_QUALITY)
    Image.fromarray(chase).save(folder / f"{shot.name}.chase.jpg", quality=JPEG_QUALITY)
    return shown


def render_trial(
    record: Record, house: House, trial: Record, number: int, args: argparse.Namespace
) -> TrialViews:
    shots = shots_of_replay_trial(house, trial, args.spacing, args.turn)[: args.max_shots]
    dogs = [face for pose in dog_poses(record, trial) for face in placed(DOG_FACES, pose)]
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
            event = render_shot(controller, shot, args.car_height)
            shown = save_shot(event, shot, folder, dogs, args.car_height)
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
