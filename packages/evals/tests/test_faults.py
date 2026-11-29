from pathlib import Path

import pytest
from car_core import Detection
from car_evals import (
    BASELINES,
    FOUND_TOLERANCE,
    Entrant,
    HomeMap,
    Outcome,
    Report,
    grade,
    known_part,
    make_tasks,
    nearest_room_first,
    nearest_viewpoint,
    run_task,
    searcher_rng,
)
from car_sim import PHANTOM_CLEARANCE_M, Faults, HouseWorld, NavGrid, read_houses

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
HOUSES = list(read_houses(SAMPLE_FILE))
TASKS = list(make_tasks(HOUSES, 3, 1))
REPEATS = 3


def test_a_phantom_lands_farther_from_each_real_target_than_the_found_tolerance() -> None:
    assert FOUND_TOLERANCE < PHANTOM_CLEARANCE_M


def test_a_report_of_a_phantom_is_a_false_find_also_where_the_car_sees_the_target() -> None:
    graded = 0
    for task in TASKS:
        house = HOUSES[task.house_index]
        viewpoint = nearest_viewpoint(house, NavGrid(house), task.start, task.target_kind)
        assert viewpoint is not None
        faults = Faults(task.target_kind, "phantom", 0.0, 0.0, 0.0, 1.0)
        world = HouseWorld(house, viewpoint.position, faults=faults)
        real = {Detection(item.kind, item.position) for item in house.items}
        seen = world.look_around()
        phantoms = [thing for thing in seen if thing.kind == task.target_kind and thing not in real]
        assert any(thing.kind == task.target_kind and thing in real for thing in seen)
        for phantom in phantoms:
            outcome = grade(Report(phantom), task.target_kind, house, [world.trail[0]])
            assert outcome is Outcome.FALSE_FIND
            graded += 1

    assert graded > 0


@pytest.mark.parametrize("entrant", BASELINES, ids=lambda entrant: entrant.name)
def test_each_baseline_ends_when_each_drive_and_each_look_fails(entrant: Entrant) -> None:
    for task in TASKS:
        house = HOUSES[task.house_index]
        grid = NavGrid(house)
        home = HomeMap(house if entrant.knows_every_item else known_part(house), grid)
        faults = Faults(task.target_kind, "always", 1.0, 1.0, 1.0, 1.0)
        world = HouseWorld(house, task.start, faults=faults)

        report = entrant.search(world, home, task.target_kind, searcher_rng(task))

        looked_from = [world.trail[step] for step in world.look_steps]
        assert grade(report, task.target_kind, house, looked_from) is not Outcome.SUCCESS


def test_each_searcher_meets_the_failures_of_the_task_and_the_repeat() -> None:
    twins = [Entrant("first", nearest_room_first), Entrant("second", nearest_room_first)]
    trails_differ_between_repeats = False
    for task in TASKS:
        trials = run_task(task, HOUSES[task.house_index], twins, REPEATS, faults=True)
        first, second = trials[:REPEATS], trials[REPEATS:]

        assert [trial.trail for trial in first] == [trial.trail for trial in second]
        assert [trial.faults_met for trial in first] == [trial.faults_met for trial in second]
        trails_differ_between_repeats |= len({trial.trail for trial in first}) > 1

    assert trails_differ_between_repeats


def test_with_failures_off_no_trial_meets_a_failure() -> None:
    trials = run_task(TASKS[0], HOUSES[TASKS[0].house_index], BASELINES, REPEATS)

    assert all(not trial.faults_met for trial in trials)
