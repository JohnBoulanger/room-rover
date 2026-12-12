"""Draws faces in the world into a rendered frame with the depth image of the same camera. It skips
the faces that point away, draws far faces first, and draws a pixel only where the face is
nearer than the depth plus 0.04 m. `perception/drive_views.py` uses it for the car and the dog.
The share it returns counts only the faces marked `counted`, the car.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from car_core import Pose2D
from car_sim import Face
from PIL import Image, ImageDraw

type Vector = tuple[float, float, float]
type Colour = tuple[int, int, int]

NEAR_PLANE_M = 0.05
DEPTH_SLACK_M = 0.04
LIGHT: Vector = (0.32, 0.25, 0.91)
AMBIENT = 0.5


@dataclass(frozen=True, slots=True)
class View:
    eye: Vector
    yaw_deg: float
    pitch_deg: float
    fov_deg: float


@dataclass(frozen=True, slots=True)
class WorldFace:
    corners: tuple[Vector, ...]
    normal: Vector
    colour: Colour
    counted: bool = False


def dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def camera_axes(yaw_deg: float, pitch_deg: float) -> tuple[Vector, Vector, Vector]:
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    forward = (math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    right = (math.cos(yaw), 0.0, -math.sin(yaw))
    up = (math.sin(yaw) * math.sin(pitch), math.cos(pitch), math.cos(yaw) * math.sin(pitch))
    return right, up, forward


def in_world(pose: Pose2D, local: Vector) -> Vector:
    forward, left, up = local
    cos, sin = math.cos(pose.yaw), math.sin(pose.yaw)
    return (pose.x + forward * cos - left * sin, up, pose.y + forward * sin + left * cos)


def turned(pose: Pose2D, local: Vector) -> Vector:
    forward, left, up = local
    cos, sin = math.cos(pose.yaw), math.sin(pose.yaw)
    return (forward * cos - left * sin, up, forward * sin + left * cos)


def lit(colour: Colour, normal: Vector) -> Colour:
    length = math.sqrt(dot(normal, normal)) or 1.0
    light = (LIGHT[0], LIGHT[2], LIGHT[1])
    share = AMBIENT + (1 - AMBIENT) * max(0.0, dot(normal, light) / length)
    red, green, blue = (min(255, round(channel * share)) for channel in colour)
    return red, green, blue


def placed(faces: Sequence[Face], pose: Pose2D) -> list[WorldFace]:
    return [
        WorldFace(
            tuple(in_world(pose, corner) for corner in face.corners),
            turned(pose, face.normal),
            lit(face.colour, turned(pose, face.normal)),
        )
        for face in faces
    ]


def draw_faces(
    pixels: np.ndarray, depth: np.ndarray, view: View, faces: Sequence[WorldFace]
) -> tuple[np.ndarray, float]:
    height, width = depth.shape
    focal = (height / 2) / math.tan(math.radians(view.fov_deg) / 2)
    right, up, forward = camera_axes(view.yaw_deg, view.pitch_deg)
    shown: list[tuple[float, Colour, list[tuple[float, float]], bool]] = []
    for face in faces:
        centre = tuple(sum(corner[axis] for corner in face.corners) / 4 for axis in range(3))
        to_eye = (view.eye[0] - centre[0], view.eye[1] - centre[1], view.eye[2] - centre[2])
        if dot(face.normal, to_eye) <= 0:
            continue
        offsets = [
            (corner[0] - view.eye[0], corner[1] - view.eye[1], corner[2] - view.eye[2])
            for corner in face.corners
        ]
        depths = [dot(offset, forward) for offset in offsets]
        if min(depths) <= NEAR_PLANE_M:
            continue
        outline = [
            (width / 2 + focal * dot(o, right) / d, height / 2 - focal * dot(o, up) / d)
            for o, d in zip(offsets, depths, strict=True)
        ]
        shown.append((sum(depths) / len(depths), face.colour, outline, face.counted))
    drawn = pixels.copy()
    outline_pixels = shown_pixels = 0
    for face_depth, colour, outline, counted in sorted(shown, key=lambda entry: -entry[0]):
        left = max(0, math.floor(min(x for x, _ in outline)))
        top = max(0, math.floor(min(y for _, y in outline)))
        right_edge = min(width, math.ceil(max(x for x, _ in outline)) + 1)
        bottom = min(height, math.ceil(max(y for _, y in outline)) + 1)
        if left >= right_edge or top >= bottom:
            continue
        mask_image = Image.new("L", (right_edge - left, bottom - top))
        ImageDraw.Draw(mask_image).polygon([(x - left, y - top) for x, y in outline], fill=255)
        mask = np.asarray(mask_image) > 0
        window = depth[top:bottom, left:right_edge]
        inside = mask & (window > face_depth - DEPTH_SLACK_M)
        drawn[top:bottom, left:right_edge][inside] = colour
        if counted:
            outline_pixels += int(mask.sum())
            shown_pixels += int(inside.sum())
    return drawn, shown_pixels / outline_pixels if outline_pixels else 0.0
