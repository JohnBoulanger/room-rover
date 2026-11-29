import argparse
import gzip
import json
import random
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path
from typing import Any

import numpy as np
import Xlib.display
from ai2thor.controller import Controller
from ai2thor.server import Event
from car_core import FURNITURE_KINDS, House, Item, Point2D
from car_sim import has_clear_line, items_in_the_open, load_house
from PIL import Image

WIDTH = 1280
HEIGHT = 720
VERTICAL_FOV_DEG = 67.0
CAMERA_HEIGHTS_M = (0.3, 1.0)
HEADINGS = 4
JPEG_QUALITY = 95
AWAY = {"x": -30.0, "y": 0.9, "z": -30.0}
DISPLAY_WAIT_S = 300

type Record = dict[str, Any]


@dataclass(frozen=True, slots=True)
class Scene:
    house: House
    kinds: list[str]
    tracked: list[Item]
    small_in_the_open: frozenset[str]


def is_small(item: Item) -> bool:
    return item.holder_id is not None and item.kind not in FURNITURE_KINDS


def scene_of(record: Record) -> Scene:
    house = load_house(record)
    small_in_the_open = frozenset(item.id for item in items_in_the_open(house) if is_small(item))
    kinds = sorted({item.kind for item in house.items if item.id in small_in_the_open})
    tracked = [item for item in house.items if item.kind in kinds]
    return Scene(house, kinds, tracked, small_in_the_open)


def read_records(path: Path, count: int) -> Iterator[Record]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        yield from (json.loads(line) for line in islice(file, count))


def color_key(pixels: np.ndarray) -> np.ndarray:
    channels = pixels.astype(np.int64)
    return (channels[..., 0] << 16) | (channels[..., 1] << 8) | channels[..., 2]


def objects_in_frame(segmentation: np.ndarray, color_ids: dict[int, str]) -> list[Record]:
    keys = color_key(segmentation)
    found: list[Record] = []
    for key, count in zip(*np.unique(keys, return_counts=True), strict=True):
        object_id = color_ids.get(int(key))
        if object_id is None:
            continue
        rows, columns = np.nonzero(keys == key)
        box = [int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1]
        found.append({"id": object_id, "pixels": int(count), "box": box})
    return found


def item_records(scene: Scene, metadata: Sequence[Record], eye: Point2D) -> dict[str, Record]:
    boxes = {thing["objectId"]: thing["axisAlignedBoundingBox"] for thing in metadata}
    records: dict[str, Record] = {}
    for item in scene.tracked:
        box = boxes.get(item.id)
        if box is None:
            continue
        centre = Point2D(box["center"]["x"], box["center"]["z"])
        records[item.id] = {
            "kind": item.kind,
            "distance": round(eye.distance_to(centre), 3),
            "size": round(max(box["size"].values()), 3),
            "small": is_small(item),
            "clear_line": item.id in scene.small_in_the_open
            and has_clear_line(scene.house, eye, item.position),
        }
    return records


def look_positions(
    controller: Controller, house: House, rng: random.Random, count: int
) -> list[Point2D]:
    reachable = controller.step(action="GetReachablePositions").metadata["actionReturn"]
    points = [Point2D(spot["x"], spot["z"]) for spot in reachable]
    inside = [point for point in points if house.room_at(point) is not None]
    return rng.sample(inside, min(count, len(inside)))


def add_cameras_and_hide_agent(controller: Controller) -> None:
    for height in CAMERA_HEIGHTS_M:
        controller.step(
            action="AddThirdPartyCamera",
            position={"x": 0.0, "y": height, "z": 0.0},
            rotation={"x": 0.0, "y": 0.0, "z": 0.0},
            fieldOfView=VERTICAL_FOV_DEG,
        )
    controller.step(action="Teleport", position=AWAY, forceAction=True)


def move_camera(
    controller: Controller, camera: int, eye: Point2D, heading: float, *, render: bool
) -> Event:
    return controller.step(
        action="UpdateThirdPartyCamera",
        thirdPartyCameraId=camera,
        position={"x": eye.x, "y": CAMERA_HEIGHTS_M[camera], "z": eye.y},
        rotation={"x": 0.0, "y": heading, "z": 0.0},
        renderImage=render,
    )


def render_heading(controller: Controller, eye: Point2D, heading: float) -> Event:
    last = len(CAMERA_HEIGHTS_M) - 1
    for camera in range(last):
        move_camera(controller, camera, eye, heading, render=False)
    return move_camera(controller, last, eye, heading, render=True)


def color_ids_of(event: Event, wanted: set[str]) -> dict[int, str]:
    return {
        (color[0] << 16) | (color[1] << 8) | color[2]: object_id
        for color, object_id in event.color_to_object_id.items()
        if object_id in wanted
    }


def render_house(
    controller: Controller, number: int, scene: Scene, args: argparse.Namespace
) -> Iterator[Record]:
    rng = random.Random(f"{args.seed}-{number}")
    wanted = {item.id for item in scene.tracked}
    eyes = look_positions(controller, scene.house, rng, args.looks)
    add_cameras_and_hide_agent(controller)
    for look, eye in enumerate(eyes):
        base = rng.uniform(0.0, 360.0 / HEADINGS)
        frames: list[Record] = []
        for turn in range(HEADINGS):
            heading = round(base + turn * 360.0 / HEADINGS, 1)
            event = render_heading(controller, eye, heading)
            color_ids = color_ids_of(event, wanted)
            for camera, height in enumerate(CAMERA_HEIGHTS_M):
                name = f"h{number:04d}_l{look:02d}_t{turn}_{round(height * 100)}cm.jpg"
                Image.fromarray(event.third_party_camera_frames[camera]).save(
                    args.out / "images" / name, quality=JPEG_QUALITY
                )
                segmentation = event.third_party_instance_segmentation_frames[camera]
                frames.append(
                    {
                        "height": height,
                        "heading": heading,
                        "image": name,
                        "objects": objects_in_frame(segmentation, color_ids),
                    }
                )
        yield {
            "house": number,
            "look": look,
            "x": eye.x,
            "z": eye.y,
            "kinds": scene.kinds,
            "items": item_records(scene, controller.last_event.metadata["objects"], eye),
            "frames": frames,
        }


def wait_for_display() -> None:
    deadline = time.monotonic() + DISPLAY_WAIT_S
    while time.monotonic() < deadline:
        display = Xlib.display.Display()
        screen = display.screen()
        large_enough = screen.width_in_pixels >= WIDTH and screen.height_in_pixels >= HEIGHT
        display.close()
        if large_enough:
            return
        time.sleep(1.0)
    sys.exit(f"The X display stayed smaller than {WIDTH}x{HEIGHT} for {DISPLAY_WAIT_S} s.")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render camera frames in ProcTHOR training houses with AI2-THOR, and list "
        "the objects in each frame from the instance masks."
    )
    parser.add_argument("house_file", type=Path, help="train.jsonl.gz of ProcTHOR-10K")
    parser.add_argument("--houses", type=int, default=50)
    parser.add_argument("--looks", type=int, default=12, help="positions in each house")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, default=Path.home() / "ai-car-perception" / "views")
    args = parser.parse_args(argv)
    if not args.house_file.name.startswith("train"):
        parser.error("use the training houses; the test houses are reserved")
    return args


def main(argv: Sequence[str]) -> None:
    args = parse_args(argv)
    (args.out / "images").mkdir(parents=True, exist_ok=True)
    wait_for_display()
    controller: Controller | None = None
    with (args.out / "views.jsonl").open("w", encoding="utf-8") as views:
        for number, record in enumerate(read_records(args.house_file, args.houses)):
            if controller is None:
                controller = Controller(
                    scene=record,
                    width=WIDTH,
                    height=HEIGHT,
                    fieldOfView=VERTICAL_FOV_DEG,
                    renderInstanceSegmentation=True,
                    gridSize=0.25,
                )
            else:
                controller.reset(scene=record)
            for look in render_house(controller, number, scene_of(record), args):
                views.write(json.dumps(look) + "\n")
            sys.stdout.write(f"house {number} done\n")
            sys.stdout.flush()
    if controller is not None:
        controller.stop()


if __name__ == "__main__":
    main(sys.argv[1:])
