import argparse
import json
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from ai2thor.controller import Controller
from render_views import wait_for_display

SPOT = {"x": 1.5, "y": 0.0, "z": 1.5}
CENTIMETRES = 2
RESET_EVERY = 100


def measure(controller: Controller, asset_id: str) -> list[float] | None:
    probe = f"probe|{asset_id}"
    event = controller.step(
        action="SpawnAsset",
        assetId=asset_id,
        generatedId=probe,
        position=SPOT,
        rotation={"x": 0.0, "y": 0.0, "z": 0.0},
    )
    found = next((o for o in event.metadata["objects"] if o["objectId"] == probe), None)
    if found is None:
        return None
    size = found["axisAlignedBoundingBox"]["size"]
    controller.step(action="DisableObject", objectId=probe)
    return [round(size[axis], CENTIMETRES) for axis in ("x", "y", "z")]


def main(argv: Sequence[str]) -> None:
    parser = argparse.ArgumentParser(
        description="Spawn each AI2-THOR asset alone at rotation 0 and save the size of its box: "
        "x and z across the floor and y up, in metres."
    )
    parser.add_argument("--out", type=Path, required=True, help="the JSON file to write")
    args = parser.parse_args(argv)
    wait_for_display()
    controller = Controller(scene="Procedural", width=64, height=64)
    try:
        assets = controller.step(action="GetAssetDatabase").metadata["actionReturn"]
        sizes: dict[str, list[float]] = {}
        failed: list[str] = []
        for done, asset_id in enumerate(sorted(assets), start=1):
            size = measure(controller, asset_id)
            if size is None:
                failed.append(asset_id)
            else:
                sizes[asset_id] = size
            if done % RESET_EVERY == 0:
                controller.reset(scene="Procedural")
            if done % 200 == 0:
                sys.stdout.write(f"{done} of {len(assets)} assets\n")
                sys.stdout.flush()
    finally:
        controller.stop()
    lines = ",\n".join(f"{json.dumps(key)}: {json.dumps(sizes[key])}" for key in sorted(sizes))
    header = f'"ai2thor": {json.dumps(version("ai2thor"))},\n"axes": "x y z at rotation 0",\n'
    args.out.write_text("{\n" + header + '"sizes": {\n' + lines + "\n}\n}\n", encoding="utf-8")
    sys.stdout.write(f"Measured {len(sizes)} assets. Not spawned: {len(failed)} {failed[:10]}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
