import json
from functools import cache
from pathlib import Path

import pytest
from car_agent import DEFAULT_LIMITS, ScriptedModel, ToolCall, Turn
from car_core import House, Item, Opening, Point2D, Room
from car_evals import (
    PLAIN_LIST_ENTRANT,
    FindTrial,
    NamedArea,
    NamingCount,
    Outcome,
    RowEntrant,
    RowTask,
    RowTrial,
    make_dog_row_task,
    make_row_task,
    make_row_tasks,
    model_row_entrants,
    nearest_viewpoint,
    price_of,
    rooms_named_right,
    run_row,
    run_rows,
    summarise_rows,
    target_kinds,
)
from car_evals.cli import main
from car_evals.rows import is_in_row_view, row_house
from car_sim import DOG, NavGrid, hiding_spots, read_houses
from strands.models import Model

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
LOOK = ToolCall("look_around", {})
GIVE_UP = ToolCall("give_up", {"reason": "It is not here."})


def go(place: str) -> ToolCall:
    return ToolCall("go_to", {"place": place})


def name(area: str, kind: str) -> ToolCall:
    return ToolCall("name_area", {"area": area, "room_kind": kind})


def report(thing: str) -> ToolCall:
    return ToolCall("report_found", {"name": thing})


HOUSE_2_ROW: list[Turn] = [
    ["A desk lamp stands on a desk. First I look.", LOOK],
    [name("Area_1", "Kitchen"), name("Area_2", "LivingRoom"), go("Frontier_2")],
    [LOOK],
    [name("Area_3", "Bedroom"), go("Frontier_6")],
    [LOOK, LOOK],
    [report("DeskLamp_1")],
    ["My notes show CounterTop_1 in the kitchen.", go("CounterTop_1")],
    [LOOK, LOOK],
    [report("Toaster_1")],
    [LOOK, LOOK],
    [report("CreditCard_1")],
]


@cache
def houses() -> tuple[House, ...]:
    return tuple(read_houses(SAMPLE_FILE))


@cache
def house_2_task() -> RowTask:
    return list(make_row_tasks(houses(), 1, 1, 3))[2]


def model_agent(script: list[Turn], *, no_notes: bool = False) -> list[RowEntrant]:
    model = ScriptedModel(script)
    return model_row_entrants(
        model, price_of("claude-haiku-4-5"), DEFAULT_LIMITS, no_notes=no_notes
    )


def test_a_row_task_has_distinct_small_targets_that_the_car_can_see() -> None:
    house = houses()[2]

    task = make_row_task(house, 2, seed=7, length=4)

    assert task is not None
    assert len(set(task.targets)) == 4
    assert set(task.targets) <= set(target_kinds(house))
    assert task == make_row_task(house, 2, seed=7, length=4)
    assert NavGrid(house).snap_to_cell(task.start) is not None


def test_a_house_with_too_few_kinds_of_targets_gives_no_row() -> None:
    house = houses()[0]

    assert make_row_task(house, 0, seed=1, length=len(target_kinds(house)) + 1) is None


def test_the_plain_list_finds_each_target_of_a_row_and_keeps_one_trail() -> None:
    task = house_2_task()

    (trial,) = run_row(task, houses()[2], [PLAIN_LIST_ENTRANT])

    assert [find.target_kind for find in trial.finds] == list(task.targets)
    assert all(find.outcome is Outcome.SUCCESS for find in trial.finds)
    assert trial.finds[0].first_step == 0
    assert [find.first_step for find in trial.finds] == sorted(
        find.first_step for find in trial.finds
    )
    assert sum(find.looks for find in trial.finds) == len(trial.look_steps)
    assert sum(find.path_m for find in trial.finds) == pytest.approx(
        sum(a.distance_to(b) for a, b in zip(trial.trail, trial.trail[1:], strict=False))
    )
    assert trial.scans[0].trail_index == 0


def test_the_plain_list_finds_a_target_that_it_saw_in_an_earlier_find_without_a_new_search() -> (
    None
):
    (trial,) = run_row(house_2_task(), houses()[2], [PLAIN_LIST_ENTRANT])

    credit_card = trial.finds[2]
    assert credit_card.outcome is Outcome.SUCCESS
    assert credit_card.path_m == 0.0
    assert credit_card.spl == 1.0


def test_the_model_agent_keeps_its_notes_and_names_from_find_to_find() -> None:
    (trial,) = run_row(house_2_task(), houses()[2], model_agent(HOUSE_2_ROW))

    assert [find.outcome for find in trial.finds] == [Outcome.SUCCESS] * 3
    assert all(find.model_use is not None for find in trial.finds)
    named = {area.area_id: area for area in trial.areas}
    assert named["area_1"] == NamedArea("area_1", "Kitchen", "Kitchen")
    assert named["area_3"].given_kind == "Bedroom"
    assert rooms_named_right([trial]) == {"model agent": NamingCount(len(trial.areas), 3, 3)}


def test_the_model_agent_with_no_notes_starts_each_find_with_no_names() -> None:
    script: list[Turn] = [[LOOK, name("Area_1", "Kitchen")], [GIVE_UP], [GIVE_UP], [GIVE_UP]]
    model = ScriptedModel(script)
    entrants = model_row_entrants(
        model, price_of("claude-haiku-4-5"), DEFAULT_LIMITS, no_notes=True
    )

    (trial,) = run_row(house_2_task(), houses()[2], entrants[1:])

    second_find_text = model.requests[2].messages[0]["content"][0].get("text", "")
    assert trial.searcher == "model agent, no notes"
    assert "Area_1 (Kitchen)" not in second_find_text
    assert "(the notes have no thing here)" in second_find_text
    assert [area.given_kind for area in trial.areas if area.area_id == "area_1"] == ["Kitchen"]


def test_spl_is_one_for_a_found_target_with_no_drive_and_zero_for_a_miss() -> None:
    found = FindTrial(0, "Mug", Outcome.SUCCESS, 0.0, 0.0, 6.3, 1, 0)
    missed = FindTrial(0, "Mug", Outcome.NOT_FOUND, 3.0, 9.0, 60.0, 4, 0)
    longer = FindTrial(0, "Mug", Outcome.SUCCESS, 3.0, 6.0, 60.0, 4, 0)

    assert (found.spl, missed.spl, longer.spl) == (1.0, 0.0, 0.5)


def test_the_summary_has_one_line_for_each_searcher_and_place_in_the_row() -> None:
    trials = run_rows(list(make_row_tasks(houses(), 1, 1, 3)), houses(), [PLAIN_LIST_ENTRANT])

    summaries = summarise_rows(trials)

    assert [(summary.searcher, summary.number) for summary in summaries] == [
        ("nearest place first", 0),
        ("nearest place first", 1),
        ("nearest place first", 2),
    ]
    assert all(summary.trials == len(trials) for summary in summaries)
    areas = sum(len(trial.areas) for trial in trials)
    assert rooms_named_right(trials) == {"nearest place first": NamingCount(areas, 0, 0)}


def test_the_shortest_path_of_a_later_find_starts_where_the_find_before_it_ended() -> None:
    house = houses()[2]
    (trial,) = run_row(house_2_task(), house, [PLAIN_LIST_ENTRANT])

    for find in trial.finds:
        start = trial.trail[find.first_step]
        viewpoint = nearest_viewpoint(
            house, NavGrid(house), start, find.target_kind, is_in_row_view
        )
        assert viewpoint is not None
        assert find.shortest_path_m == pytest.approx(viewpoint.path_m)
    assert trial.trail[trial.finds[1].first_step] != trial.task.start


KITCHEN = Room(
    "kitchen",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
LIVING_ROOM = Room(
    "living",
    "LivingRoom",
    (Point2D(4.0, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 4.0), Point2D(4.0, 4.0)),
)
DOOR = Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
TV_STAND = Item("TVStand|1", "TVStand", Point2D(1.0, 3.5), 0.3, "kitchen")
SMALL_TV = Item("Television|1", "Television", Point2D(1.0, 3.5), 0.7, "kitchen", "TVStand|1")
FLOOR_TV = Item("Television|2", "Television", Point2D(6.0, 2.0), 0.5, "living")


def test_a_floor_target_that_a_look_shows_through_a_door_is_a_success() -> None:
    house = House((KITCHEN, LIVING_ROOM), (DOOR,), (TV_STAND, SMALL_TV, FLOOR_TV))
    task = RowTask(0, Point2D(1.125, 1.875), ("Television",), 0)

    (trial,) = run_row(task, house, [PLAIN_LIST_ENTRANT])

    (find,) = trial.finds
    assert find.outcome is Outcome.SUCCESS
    assert (find.path_m, find.shortest_path_m, find.looks) == (0.0, 0.0, 1)


def test_run_rows_stops_before_the_next_row_when_asked() -> None:
    tasks = list(make_row_tasks(houses(), 1, 1, 2))

    trials = run_rows(tasks, houses(), [PLAIN_LIST_ENTRANT], stop_before=lambda ran: len(ran) >= 1)

    assert len(trials) == 1
    assert isinstance(trials[0], RowTrial)


ROW_COMMAND = [str(SAMPLE_FILE), "--houses", "3", "--tasks-per-house", "1", "--row", "3"]


def test_the_row_option_prints_one_line_for_each_place_in_the_row_and_writes_the_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "rows.json"

    main([*ROW_COMMAND, "--out", str(out)])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("Unknown home: each task is a row of 3 targets")
    assert lines[1] == "3 rows in 3 houses, 1 trials for each row"
    assert lines[2].split()[:4] == ["searcher", "find", "trials", "success"]
    assert [line.split()[3] for line in lines[3:6]] == ["1", "2", "3"]
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["row"] == 3
    assert len(result["rows"]) == 3
    row = result["rows"][0]
    assert len(row["finds"]) == 3
    assert row["scans"][0][0] == 0
    assert all(len(cell) == 2 for cell in row["scans"][0][1])
    assert all(len(wall) == 2 and len(wall[0]) == 2 for wall in row["scans"][0][2])


class ModelMaker:
    def __init__(self, script: list[Turn]) -> None:
        self.script = script
        self.asked_for: list[str] = []

    def __call__(self, model_id: str) -> Model:
        self.asked_for.append(model_id)
        return ScriptedModel(self.script)


def test_the_agent_option_with_rows_adds_the_model_agent_and_counts_the_named_areas(
    capsys: pytest.CaptureFixture[str],
) -> None:
    make_model = ModelMaker(
        [[LOOK, name("Area_1", "Bathroom")], [GIVE_UP], [GIVE_UP], [GIVE_UP]] * 3
    )

    main([*ROW_COMMAND, "--agent", "claude-haiku-4-5", "--max-cost", "7"], make_model)

    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == (
        "Model agent: claude-haiku-4-5. Cost bound of one row: 1 model agents x 1 trials x 3 "
        "finds x 400000 tokens at the output price of US$5.0 for each million tokens = US$6.00. "
        "The run stops before a row when the measured cost plus this bound is above --max-cost "
        "US$7.00."
    )
    assert [line.split()[:4] for line in lines if line.startswith("model agent")] == [
        ["model", "agent", "1", "3"],
        ["model", "agent", "2", "3"],
        ["model", "agent", "3", "3"],
    ]
    assert lines[-2].startswith("Room kinds: model agent named 3 of ")
    assert lines[-1] == "Measured model cost: US$0.0180."


def test_the_row_run_stops_before_the_row_whose_bound_does_not_fit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(
        [*ROW_COMMAND, "--agent", "claude-haiku-4-5", "--max-cost", "6.001"],
        ModelMaker([[GIVE_UP]] * 9),
    )

    out = capsys.readouterr().out.splitlines()
    assert out[2] == "1 rows in 3 houses, 1 trials for each row"
    assert out[-1].startswith("Stopped before row 2 of 3: the measured cost US$")


def test_no_notes_adds_the_second_model_agent_and_doubles_the_bound(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(
        [
            *ROW_COMMAND,
            "--max-tasks",
            "1",
            "--agent",
            "claude-haiku-4-5",
            "--no-notes",
            "--max-cost",
            "13",
        ],
        ModelMaker([[GIVE_UP]] * 6),
    )

    out = capsys.readouterr().out
    assert "Cost bound of one row: 2 model agents x 1 trials x 3 finds" in out
    assert "model agent, no notes" in out


@pytest.mark.parametrize(
    ("options", "error"),
    [
        (["--no-notes"], "--no-notes needs --row and --agent"),
        (["--row", "3", "--no-notes"], "--no-notes needs --row and --agent"),
        (["--row", "3", "--faults"], "--row does not work with --faults"),
        (["--row", "3", "--find-again"], "--row does not work with --find-again"),
        (["--row", "3", "--condition", "rooms"], "--row does not work with --condition rooms"),
        (["--row", "3", "--agent", "--design", "rated"], "--row does not work with --design rated"),
        (["--row", "0"], "a row must have 1 target or more"),
        (["--dog", "--row", "3"], "--dog makes a row of 1 target"),
        (["--house", "2"], "--house needs --row or --dog"),
        (["--dog", "--house", "-1"], "--house needs --row or --dog and an index of 0 or more"),
        (["--dog", "--house", "9"], "has 3 houses, so it has no house 9"),
    ],
)
def test_options_that_do_not_fit_the_row_mode_are_errors(
    options: list[str], error: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), *options])

    assert error in capsys.readouterr().err


def test_the_start_of_a_row_is_a_cell_centre() -> None:
    task = house_2_task()

    assert task.start == Point2D(4.875, 8.625)


def test_a_dog_row_hides_the_dog_under_a_table_out_of_sight_in_another_room() -> None:
    house = houses()[2]

    task = make_dog_row_task(house, 2, seed=5)

    assert task is not None
    assert task.dog is not None
    assert task.targets == (DOG,)
    assert task == make_dog_row_task(house, 2, seed=5)
    assert task.dog.holder_id in {spot.id for spot in hiding_spots(house)}
    home = row_house(task, house)
    start_room = home.room_at(task.start)
    assert start_room is not None
    assert start_room.id != task.dog.room_id
    viewpoint = nearest_viewpoint(home, NavGrid(home), task.start, DOG, is_in_row_view)
    assert viewpoint is not None
    assert viewpoint.path_m > 0


def test_a_house_with_no_kitchen_or_living_room_table_gives_no_dog_row() -> None:
    assert make_dog_row_task(houses()[0], 0, seed=1) is None


def test_the_dog_option_runs_a_row_of_one_dog_in_the_chosen_house_and_writes_its_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "dog.json"

    main([str(SAMPLE_FILE), "--dog", "--house", "2", "--tasks-per-house", "1", "--out", str(out)])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("Unknown home: each task is a row of 1 targets")
    assert lines[1].startswith("Dog: each row hides a dog under a dining table")
    assert lines[2] == "1 rows in 1 houses, 1 trials for each row"
    assert lines[4].split()[:6] == ["nearest", "place", "first", "1", "1", "100.0%"]
    row = json.loads(out.read_text(encoding="utf-8"))["rows"][0]
    assert row["house_index"] == 2
    assert row["targets"] == [DOG]
    assert row["dog_under"] in {spot.id for spot in hiding_spots(houses()[2])}
