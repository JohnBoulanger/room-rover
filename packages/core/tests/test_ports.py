import dataclasses

import pytest
from car_core import NavResult, NavStatus, Pose2D


def test_nav_status_values_are_plain_strings() -> None:
    assert [status.value for status in NavStatus] == ["arrived", "blocked", "timed_out"]
    assert NavStatus.TIMED_OUT == "timed_out"


def test_nav_result_holds_its_fields() -> None:
    result = NavResult(NavStatus.ARRIVED, Pose2D(1.0, 2.0), duration_s=3.5)
    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == Pose2D(1.0, 2.0)
    assert result.duration_s == pytest.approx(3.5)


def test_nav_result_is_frozen() -> None:
    result = NavResult(NavStatus.BLOCKED, Pose2D(0.0, 0.0), duration_s=0.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.duration_s = 1.0  # pyright: ignore[reportAttributeAccessIssue]
