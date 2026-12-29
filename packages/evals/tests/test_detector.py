import json
from pathlib import Path

import pytest
from car_agent import (
    DEFAULT_LIMITS,
    EXPLORE_PROMPT,
    RATING_PROMPT,
    SYSTEM_PROMPT,
    ScriptedModel,
    ToolCall,
    with_detector,
)
from car_core import Detection, House, Item, Point2D, Room
from car_evals import (
    PLAIN_LIST_ENTRANT,
    Entrant,
    Outcome,
    Report,
    SearchTask,
    TaskKind,
    grade,
    make_row_tasks,
    make_tasks,
    model_entrant,
    model_row_entrants,
    nearest_room_first,
    price_of,
    run_row,
    run_task,
    run_tasks,
)
from car_evals.cli import main
from car_evals.rows import RowEntrant
from car_sim import Detector, HouseWorld, read_houses

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
HOUSES = list(read_houses(SAMPLE_FILE))
TASKS = list(make_tasks(HOUSES, 3, 1))
REPEATS = 3
HAIKU = price_of("claude-haiku-4-5")

HALL = Room(
    "hall",
    "LivingRoom",
    (Point2D(0.0, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 3.0), Point2D(0.0, 3.0)),
)
TABLE = Item("DiningTable|1", "DiningTable", Point2D(7.0, 1.5), 0.4, "hall")
MUG = Item("Mug|1", "Mug", Point2D(7.0, 1.5), 0.85, "hall", holder_id="DiningTable|1")
HALL_HOUSE = House((HALL,), (), (TABLE, MUG))
FAR_EYE = Point2D(1.0, 1.5)


def test_with_the_detector_a_report_counts_when_a_look_returned_the_target() -> None:
    report = Report(Detection("Mug", MUG.position))

    assert grade(report, "Mug", HALL_HOUSE, [FAR_EYE]) is Outcome.FALSE_FIND
    assert grade(report, "Mug", HALL_HOUSE, [FAR_EYE], found_ids={"Mug|1"}) is Outcome.SUCCESS
    near = Point2D(6.0, 1.5)
    assert grade(report, "Mug", HALL_HOUSE, [near]) is Outcome.SUCCESS
    assert grade(report, "Mug", HALL_HOUSE, [near], found_ids=set()) is Outcome.FALSE_FIND


def test_with_the_detector_a_report_of_a_target_on_the_floor_is_a_success() -> None:
    floor_mug = Item("Mug|2", "Mug", Point2D(4.0, 0.5), 0.05, "hall")
    house = House((HALL,), (), (TABLE, MUG, floor_mug))
    world = HouseWorld(house, FAR_EYE, detector=Detector("floor"), target_kind="Mug")

    seen = world.look_around()

    assert Detection("Mug", floor_mug.position) in seen
    report = Report(Detection("Mug", floor_mug.position))
    found_ids = world.returned_ids[0]
    assert grade(report, "Mug", house, [FAR_EYE], found_ids=found_ids) is Outcome.SUCCESS


@pytest.mark.slow
def test_each_searcher_meets_the_finds_of_the_task_and_the_repeat() -> None:
    twins = [Entrant("first", nearest_room_first), Entrant("second", nearest_room_first)]
    trails_differ_between_repeats = False
    for task in TASKS:
        trials = run_task(task, HOUSES[task.house_index], twins, REPEATS, detector=True)
        first, second = trials[:REPEATS], trials[REPEATS:]

        assert [trial.trail for trial in first] == [trial.trail for trial in second]
        assert [trial.outcome for trial in first] == [trial.outcome for trial in second]
        trails_differ_between_repeats |= len({trial.trail for trial in first}) > 1

    assert trails_differ_between_repeats


def test_the_detector_changes_the_searches_and_off_keeps_the_old_ones() -> None:
    searcher = [Entrant("nearest room first", nearest_room_first)]
    off = run_tasks(TASKS, HOUSES, searcher)
    on = run_tasks(TASKS, HOUSES, searcher, detector=True)

    assert [trial.trail for trial in off] != [trial.trail for trial in on]
    assert all(trial.outcome is Outcome.SUCCESS for trial in off)
    assert all(trial.shortest_path_m > 0 for trial in on)
    assert [trial.shortest_path_m for trial in off] == [trial.shortest_path_m for trial in on]


@pytest.mark.slow
def test_a_row_with_the_detector_repeats_for_twins_and_changes_with_the_repeat() -> None:
    twins = [
        RowEntrant("first", PLAIN_LIST_ENTRANT.make),
        RowEntrant("second", PLAIN_LIST_ENTRANT.make),
    ]
    trails_differ_between_repeats = False
    for task in make_row_tasks(HOUSES, 1, 1, 3):
        house = HOUSES[task.house_index]
        trials = run_row(task, house, twins, REPEATS, detector=True)
        first, second = trials[:REPEATS], trials[REPEATS:]

        assert [trial.trail for trial in first] == [trial.trail for trial in second]
        assert [trial.finds for trial in first] == [trial.finds for trial in second]
        trails_differ_between_repeats |= len({trial.trail for trial in first}) > 1

    assert trails_differ_between_repeats


def test_the_loop_agent_gets_the_prompt_of_the_detector_only_when_asked() -> None:
    task = SearchTask(0, Point2D(1.0, 1.5), "Mug", TaskKind.FIND_ONE, seed=1)
    asked = ScriptedModel([[ToolCall("give_up", {"reason": "test"})]])
    not_asked = ScriptedModel([[ToolCall("give_up", {"reason": "test"})]])
    rated = ScriptedModel([[ToolCall("give_ratings", {"ratings": {}})]])
    entrants = [
        model_entrant(asked, HAIKU, DEFAULT_LIMITS, detector=True),
        model_entrant(not_asked, HAIKU, DEFAULT_LIMITS),
        model_entrant(rated, HAIKU, DEFAULT_LIMITS, design="rated", detector=True),
    ]

    run_task(task, HALL_HOUSE, entrants, detector=True)

    assert asked.requests[0].system_prompt == with_detector(SYSTEM_PROMPT)
    assert not_asked.requests[0].system_prompt == SYSTEM_PROMPT
    assert rated.requests[0].system_prompt == RATING_PROMPT


def test_the_explore_agent_with_the_detector_gets_the_prompt_of_the_detector() -> None:
    task = next(iter(make_row_tasks(HOUSES, 1, 1, 1)))
    model = ScriptedModel([[ToolCall("give_up", {"reason": "test"})]])
    entrants = model_row_entrants(model, HAIKU, DEFAULT_LIMITS, detector=True)

    run_row(task, HOUSES[task.house_index], entrants, detector=True)

    assert model.requests[0].system_prompt == with_detector(EXPLORE_PROMPT)


@pytest.mark.slow
def test_the_detector_option_names_itself_first_counts_after_the_table_and_writes_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "detector.json"

    main([str(SAMPLE_FILE), "--houses", "3", "--detector", "owlv2", "--out", str(out)])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith(
        "Detector: OWLv2 with a camera at 1 m, a chance to find each small object for each "
        "distance band, and a phantom with 0.05 for each look."
    )
    assert lines[-1].startswith("Failures met (blocked drives, timeouts, misses, phantoms): ")
    assert json.loads(out.read_text(encoding="utf-8"))["detector"] == "owlv2"


@pytest.mark.slow
def test_the_row_option_takes_the_detector_and_writes_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "rows.json"

    main(
        [str(SAMPLE_FILE), "--houses", "3", "--row", "2", "--detector", "owlv2", "--out", str(out)]
    )

    assert "Detector: OWLv2 with a camera at 1 m" in capsys.readouterr().out.splitlines()[0]
    assert json.loads(out.read_text(encoding="utf-8"))["detector"] == "owlv2"


def test_the_dog_does_not_take_the_detector(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), "--dog", "--detector", "owlv2"])

    assert "--dog does not work with --detector" in capsys.readouterr().err
