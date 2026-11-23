import dataclasses

import pytest
from car_core import Detection, NavResult, NavStatus, Point2D, Pose2D


def test_nav_status_values_are_plain_strings() -> None:
    assert [status.value for status in NavStatus] == ["arrived", "blocked", "timed_out"]
    assert NavStatus.TIMED_OUT == "timed_out"


def test_nav_result_holds_its_fields() -> None:
    result = NavResult(NavStatus.ARRIVED, Pose2D(1.0, 2.0), duration_s=3.5)
    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == Pose2D(1.0, 2.0)
    assert result.duration_s == pytest.approx(3.5)


def test_a_detection_holds_a_kind_and_a_position_and_no_item_id() -> None:
    detection = Detection("RemoteControl", Point2D(7.1, 1.2))

    assert detection.kind == "RemoteControl"
    assert detection.position == Point2D(7.1, 1.2)
    assert [field.name for field in dataclasses.fields(detection)] == ["kind", "position"]


def test_nav_result_is_frozen() -> None:
    result = NavResult(NavStatus.BLOCKED, Pose2D(0.0, 0.0), duration_s=0.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.duration_s = 1.0  # pyright: ignore[reportAttributeAccessIssue]
