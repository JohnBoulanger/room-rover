import math

import pytest
from car_core import Clock, Localizer, Navigator, NavStatus, Pose2D, Speaker
from car_sim import FakeWorld, SimClock, SimLocalizer, SimNavigator, SimSpeaker

START = Pose2D(0.0, 0.0)


def test_clock_starts_at_zero() -> None:
    clock: Clock = SimClock()
    assert clock.now() == 0.0


def test_clock_advances_by_the_given_seconds() -> None:
    clock = SimClock()
    clock.advance(1.5)
    clock.advance(0.0)
    clock.advance(2.0)
    assert clock.now() == pytest.approx(3.5)


def test_clock_rejects_a_negative_step() -> None:
    clock = SimClock()
    with pytest.raises(ValueError, match="back"):
        clock.advance(-0.1)
    assert clock.now() == 0.0


def test_world_defaults() -> None:
    world = FakeWorld(START)
    assert world.speed_mps == pytest.approx(0.3)
    assert world.clock.now() == 0.0
    assert world.spoken == []


@pytest.mark.parametrize("speed", [0.0, -1.0])
def test_world_rejects_a_speed_that_is_not_positive(speed: float) -> None:
    with pytest.raises(ValueError, match="greater than 0"):
        FakeWorld(START, speed_mps=speed)


def test_block_and_unblock_a_goal() -> None:
    world = FakeWorld(START)
    goal = Pose2D(1.0, 1.0)
    assert not world.is_blocked(goal)
    world.block(goal)
    assert world.is_blocked(goal)
    assert not world.is_blocked(Pose2D(2.0, 2.0))
    world.unblock(goal)
    assert not world.is_blocked(goal)


def test_unblock_a_goal_that_is_not_blocked_does_nothing() -> None:
    world = FakeWorld(START)
    world.unblock(Pose2D(1.0, 1.0))
    assert not world.is_blocked(Pose2D(1.0, 1.0))


@pytest.mark.parametrize("timeout_s", [0.0, -5.0])
def test_navigator_rejects_a_timeout_that_is_not_positive(timeout_s: float) -> None:
    nav: Navigator = SimNavigator(FakeWorld(START))
    with pytest.raises(ValueError, match="greater than 0"):
        nav.go_to(Pose2D(1.0, 0.0), timeout_s=timeout_s)


def test_navigator_arrives_when_the_trip_fits_in_the_timeout() -> None:
    world = FakeWorld(START, speed_mps=0.5)
    nav: Navigator = SimNavigator(world)
    goal = Pose2D(3.0, 4.0, yaw=1.0)

    result = nav.go_to(goal, timeout_s=10.0)

    assert result.status is NavStatus.ARRIVED
    assert result.final_pose == goal
    assert result.duration_s == pytest.approx(10.0)
    assert world.pose == goal
    assert world.clock.now() == pytest.approx(10.0)


def test_navigator_arrives_at_once_when_already_at_the_goal() -> None:
    world = FakeWorld(START)
    nav: Navigator = SimNavigator(world)

    result = nav.go_to(START, timeout_s=1.0)

    assert result.status is NavStatus.ARRIVED
    assert result.duration_s == 0.0
    assert world.clock.now() == 0.0


def test_navigator_reports_a_blocked_goal_and_does_not_move() -> None:
    world = FakeWorld(START)
    nav: Navigator = SimNavigator(world)
    goal = Pose2D(1.0, 0.0)
    world.block(goal)

    result = nav.go_to(goal, timeout_s=10.0)

    assert result.status is NavStatus.BLOCKED
    assert result.final_pose == START
    assert result.duration_s == 0.0
    assert world.pose == START
    assert world.clock.now() == 0.0


def test_navigator_moves_part_of_the_way_when_it_times_out() -> None:
    world = FakeWorld(Pose2D(1.0, 1.0), speed_mps=0.5)
    nav: Navigator = SimNavigator(world)
    goal = Pose2D(1.0, 11.0)

    result = nav.go_to(goal, timeout_s=4.0)

    assert result.status is NavStatus.TIMED_OUT
    assert result.duration_s == pytest.approx(4.0)
    assert result.final_pose.x == pytest.approx(1.0)
    assert result.final_pose.y == pytest.approx(3.0)
    assert result.final_pose.yaw == pytest.approx(math.pi / 2)
    assert world.pose == result.final_pose
    assert world.clock.now() == pytest.approx(4.0)


def test_navigator_faces_the_direction_of_travel_after_a_timeout() -> None:
    world = FakeWorld(START, speed_mps=1.0)
    nav: Navigator = SimNavigator(world)

    result = nav.go_to(Pose2D(-10.0, -10.0), timeout_s=1.0)

    assert result.final_pose.yaw == pytest.approx(-3 * math.pi / 4)
    assert result.final_pose.distance_to(START) == pytest.approx(1.0)


def test_localizer_reports_the_world_pose() -> None:
    world = FakeWorld(Pose2D(2.0, 3.0, yaw=0.5))
    localizer: Localizer = SimLocalizer(world)
    assert localizer.pose() == Pose2D(2.0, 3.0, yaw=0.5)
    world.pose = Pose2D(4.0, 5.0)
    assert localizer.pose() == Pose2D(4.0, 5.0)


def test_speaker_records_what_it_says() -> None:
    world = FakeWorld(START)
    speaker: Speaker = SimSpeaker(world)
    speaker.say("hello")
    speaker.say("on my way")
    assert world.spoken == ["hello", "on my way"]
