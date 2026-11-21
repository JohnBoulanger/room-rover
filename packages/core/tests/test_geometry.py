import dataclasses
import math

import pytest
from car_core import Pose2D


def test_yaw_defaults_to_zero() -> None:
    assert Pose2D(1.0, 2.0).yaw == 0.0


def test_distance_is_straight_line_in_metres() -> None:
    assert Pose2D(0.0, 0.0).distance_to(Pose2D(3.0, 4.0)) == pytest.approx(5.0)


def test_distance_ignores_yaw() -> None:
    a = Pose2D(1.0, 1.0, yaw=0.0)
    b = Pose2D(1.0, 1.0, yaw=math.pi)
    assert a.distance_to(b) == pytest.approx(0.0)


def test_distance_is_symmetric() -> None:
    a = Pose2D(-2.0, 1.5)
    b = Pose2D(4.0, -3.0)
    assert a.distance_to(b) == pytest.approx(b.distance_to(a))


def test_pose_is_frozen() -> None:
    pose = Pose2D(1.0, 2.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        pose.x = 5.0  # pyright: ignore[reportAttributeAccessIssue]
