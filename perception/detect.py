import argparse
import json
import re
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any

import torch
from PIL import Image
from torchvision.ops import batched_nms, box_convert
from transformers import (
    AutoModelForZeroShotObjectDetection,
    AutoProcessor,
    Owlv2ForObjectDetection,
    Owlv2Processor,
)
from ultralytics import YOLOWorld, settings

WORK = Path.home() / "ai-car-perception"
WEIGHTS = WORK / "weights"
SCORE_FLOOR = 0.02
NMS_IOU = 0.5
MAX_BOXES = 300
DEVICE = "cuda"

type Record = dict[str, Any]
type Boxes = tuple[torch.Tensor, torch.Tensor, torch.Tensor]
type Scored = tuple[torch.Tensor, torch.Tensor]
type Detect = Callable[[Image.Image, Sequence[str]], Boxes]


def words(kind: str) -> str:
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", kind).lower()


def owlv2(model_name: str) -> Detect:
    processor = Owlv2Processor.from_pretrained(model_name)
    model = Owlv2ForObjectDetection.from_pretrained(model_name).to(DEVICE).eval()

    def detect(image: Image.Image, kinds: Sequence[str]) -> Boxes:
        inputs = processor(
            text=[[words(kind) for kind in kinds]], images=image, return_tensors="pt"
        ).to(DEVICE)
        outputs = model(**inputs)
        probabilities = outputs.logits[0].sigmoid()
        box_index, kind_index = torch.nonzero(probabilities >= SCORE_FLOOR, as_tuple=True)
        side = max(image.width, image.height)
        boxes = box_convert(outputs.pred_boxes[0], "cxcywh", "xyxy") * side
        return boxes[box_index], probabilities[box_index, kind_index], kind_index

    return detect


def per_kind(detect_one: Callable[[Image.Image, str], Scored]) -> Detect:
    def detect(image: Image.Image, kinds: Sequence[str]) -> Boxes:
        parts = [detect_one(image, kind) for kind in kinds]
        labels = [
            torch.full_like(part[1], index, dtype=torch.long) for index, part in enumerate(parts)
        ]
        return (
            torch.cat([part[0] for part in parts]),
            torch.cat([part[1] for part in parts]),
            torch.cat(labels),
        )

    return detect


def grounding_dino(model_name: str) -> Detect:
    processor = AutoProcessor.from_pretrained(model_name)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(model_name).to(DEVICE).eval()
    special = set(processor.tokenizer.all_special_ids)
    separator = processor.tokenizer.convert_tokens_to_ids(".")

    def detect_one(image: Image.Image, kind: str) -> Scored:
        inputs = processor(images=image, text=f"{words(kind)} .", return_tensors="pt").to(DEVICE)
        outputs = model(**inputs)
        tokens = inputs["input_ids"][0].tolist()
        phrase = [i for i, token in enumerate(tokens) if token not in special | {separator}]
        probabilities = outputs.logits[0].sigmoid()[:, phrase]
        scores = probabilities.amax(dim=1)
        scale = torch.tensor([image.width, image.height, image.width, image.height], device=DEVICE)
        boxes = box_convert(outputs.pred_boxes[0], "cxcywh", "xyxy") * scale
        keep = scores >= SCORE_FLOOR
        return boxes[keep], scores[keep]

    return per_kind(detect_one)


def yolo_world(model_name: str) -> Detect:
    WEIGHTS.mkdir(parents=True, exist_ok=True)
    settings.update({"weights_dir": str(WEIGHTS)})
    model = YOLOWorld(WEIGHTS / model_name)

    def detect_one(image: Image.Image, kind: str) -> Scored:
        model.model.set_classes([words(kind)], cache_clip_model=True)
        result = model.predict(
            image, conf=SCORE_FLOOR, imgsz=image.width, max_det=MAX_BOXES, verbose=False
        )[0]
        return result.boxes.xyxy, result.boxes.conf

    return per_kind(detect_one)


DETECTORS: dict[str, tuple[Callable[[str], Detect], str, bool]] = {
    "owlv2": (owlv2, "google/owlv2-base-patch16-ensemble", False),
    "grounding-dino": (grounding_dino, "IDEA-Research/grounding-dino-tiny", True),
    "yolo-world": (yolo_world, "yolov8l-worldv2.pt", True),
}


def frames(views: Path, houses: int | None) -> Iterator[tuple[str, list[str]]]:
    with (views / "views.jsonl").open(encoding="utf-8") as file:
        for line in file:
            look = json.loads(line)
            if houses is not None and look["house"] >= houses:
                return
            for frame in look["frames"]:
                yield frame["image"], look["kinds"]


def detections(boxes: Boxes, kinds: Sequence[str]) -> list[list[Any]]:
    xyxy, scores, labels = boxes
    keep = batched_nms(xyxy.float(), scores.float(), labels, NMS_IOU)[:MAX_BOXES]
    return [
        [kinds[int(labels[i])], round(float(scores[i]), 4), *(round(float(v), 1) for v in xyxy[i])]
        for i in keep.tolist()
    ]


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one open-vocabulary detector on the frames of render_views.py. Each "
        "frame asks for each small-object kind of its house, and each kind gets its own scores."
    )
    parser.add_argument("detector", choices=sorted(DETECTORS))
    parser.add_argument("--views", type=Path, default=WORK / "views")
    parser.add_argument("--houses", type=int, default=None, help="only the first N houses")
    return parser.parse_args(argv)


@torch.inference_mode()
def main(argv: Sequence[str]) -> None:
    args = parse_args(argv)
    build, model_name, pass_per_kind = DETECTORS[args.detector]
    detect = build(model_name)
    out = args.views / f"detections-{args.detector}.jsonl"
    with out.open("w", encoding="utf-8") as file:
        for count, (name, kinds) in enumerate(frames(args.views, args.houses)):
            image = Image.open(args.views / "images" / name).convert("RGB")
            torch.cuda.synchronize()
            start = time.perf_counter()
            boxes = detections(detect(image, kinds), kinds)
            torch.cuda.synchronize()
            elapsed_ms = (time.perf_counter() - start) * 1000
            record = {
                "image": name,
                "model": model_name,
                "ms": round(elapsed_ms, 1),
                "passes": len(kinds) if pass_per_kind else 1,
                "boxes": boxes,
            }
            file.write(json.dumps(record) + "\n")
            if count % 200 == 0:
                sys.stdout.write(f"{count} frames\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
