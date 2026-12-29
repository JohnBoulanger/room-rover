import importlib.util
import json
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from car_agent import ScriptedModel, ToolCall, Turn
from car_agent.search import HARNESS_END
from car_core import Detection, Point2D, step_crosses_segment
from car_evals.cli import main as run_the_evals
from car_sim import MappingWorld, NavGrid, read_houses

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "export_replay.py"
SAMPLE_FILE = REPO_ROOT / "packages" / "sim" / "tests" / "data" / "procthor_sample.jsonl"
DEMO_SCRIPT = REPO_ROOT / "scripts" / "make_demo_replay.py"
DEMO_FIXTURE = REPO_ROOT / "viewer" / "home-replay" / "tests" / "fixtures" / "demo-row.json"
DEMO_VIEWS_FIXTURE = DEMO_FIXTURE.with_name("demo-views.json")
CELL = 0.25
HOUSES = 3
LOOK = ToolCall("look_around", {})
ONE_SEARCH = [
    "I start in the kitchen.",
    [ToolCall("go_to", {"place": "Kitchen_1"})],
    [LOOK],
    [ToolCall("go_to", {"place": "DiningTable_1"}), LOOK],
    [ToolCall("go_to", {"place": "Nowhere_1"})],
    [ToolCall("go_to", {"place": "LivingRoom_1"})],
    [LOOK],
    [ToolCall("give_up", {"reason": "It is not in these rooms."})],
]
FURNITURE_LINE = re.compile(
    r"^  (?P<name>\w+_[0-9]+) \((?P<x>[0-9.-]+), (?P<y>[0-9.-]+)\)$", re.MULTILINE
)

pytestmark = pytest.mark.slow

type Record = dict[str, Any]


def load_the_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_replay", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


RUNS: dict[tuple[str, ...], str] = {}
EXPORTS: dict[str, str] = {}


def once(key: tuple[str, ...], out: Path, run: Callable[[], None]) -> Record:
    """Run the evals once for each key in a test process, and copy the out file after that.

    The runs are scripted, so the same arguments give the same out file. Each run takes seconds.
    """
    if key not in RUNS:
        run()
        RUNS[key] = out.read_text(encoding="utf-8")
    else:
        out.write_text(RUNS[key], encoding="utf-8")
    return json.loads(RUNS[key])


def scripted_run(out: Path, options: list[str], design: str = "loop") -> Record:
    script = ONE_SEARCH if design == "loop" else [[ToolCall("give_ratings", {"ratings": {}})]]
    arguments = [str(SAMPLE_FILE), "--houses", str(HOUSES), "--tasks-per-house", "1"]
    return once(
        ("scripted", design, *options),
        out,
        lambda: run_the_evals(
            [*arguments, *options, "--agent", "--design", design, "--out", str(out)],
            lambda _: ScriptedModel(script * 20),
        ),
    )


def export(tmp_path: Path, results: Path) -> Record:
    replay = tmp_path / "replay.json"
    text = results.read_text(encoding="utf-8")
    if text not in EXPORTS:
        load_the_script().main([str(SAMPLE_FILE), str(results), str(replay)])
        EXPORTS[text] = replay.read_text(encoding="utf-8")
    return json.loads(EXPORTS[text])


def model_trials(trials: list[Record]) -> list[Record]:
    return [trial for trial in trials if trial["searcher"] == "model agent"]


@pytest.mark.parametrize(
    "options", [[], ["--faults", "--trials", "3"], ["--find-again", "--memory"]]
)
def test_the_replay_holds_every_trial_and_the_geometry_of_each_house_that_they_use(
    tmp_path: Path, options: list[str]
) -> None:
    results = scripted_run(tmp_path / "results.json", options)

    replay = export(tmp_path, tmp_path / "results.json")

    houses = list(read_houses(SAMPLE_FILE))
    used = sorted({trial["house_index"] for trial in results["trials"]})
    assert [house["house_index"] for house in replay["houses"]] == used
    for drawn in replay["houses"]:
        house = houses[int(drawn["house_index"])]
        assert len(drawn["rooms"]) == len(house.rooms)
        assert len(drawn["openings"]) == len(house.openings)
        assert all(len(room["outline"]) >= 3 for room in drawn["rooms"])
    kept = ("searcher", "house_index", "target_kind", "outcome", "spl", "trail", "look_steps")
    assert [{key: trial[key] for key in kept} for trial in replay["trials"]] == [
        {key: trial[key] for key in kept} for trial in results["trials"]
    ]
    assert replay["faults"] == ("--faults" in options)
    assert replay["memory"] == ("--memory" in options)


def test_the_furniture_has_the_names_and_positions_that_the_agent_sees(tmp_path: Path) -> None:
    results = scripted_run(tmp_path / "results.json", [])

    replay = export(tmp_path, tmp_path / "results.json")

    houses = {house["house_index"]: house for house in replay["houses"]}
    for trial in model_trials(results["trials"]):
        first = trial["model_use"]["transcript"][0]["content"][0]["text"]
        seen = {
            line["name"]: [float(line["x"]), float(line["y"])]
            for line in FURNITURE_LINE.finditer(first)
        }
        drawn = {
            item["name"]: item["position"]
            for item in houses[int(trial["house_index"])]["furniture"]
        }
        assert seen
        assert drawn.keys() == seen.keys()
        assert all(
            abs(drawn_at - seen_at) <= 0.0051
            for name, position in seen.items()
            for drawn_at, seen_at in zip(drawn[name], position, strict=True)
        )


@pytest.mark.parametrize("options", [[], ["--faults", "--trials", "3"]])
def test_each_step_of_a_model_trial_holds_the_messages_that_caused_it(
    tmp_path: Path, options: list[str]
) -> None:
    scripted_run(tmp_path / "results.json", options)

    replay = export(tmp_path, tmp_path / "results.json")

    trials = model_trials(replay["trials"])
    drives = [
        (trial, step)
        for trial in trials
        for step in trial["steps"]
        if step["action"] == "drive" and step["place"] == "Kitchen_1"
    ]
    assert drives
    for trial, step in drives:
        asked, answered = (trial["messages"][number] for number in step["messages"])
        assert asked["lines"] == [{"label": "model calls", "text": 'go_to(place="Kitchen_1")'}]
        assert answered["lines"][0]["label"] == "tool returns"
        assert "Kitchen_1" in answered["lines"][0]["text"]
    for trial in trials:
        steps = trial["steps"]
        looks = [step["trail_index"] for step in steps if step["action"] == "look"]
        numbered = sorted({number for step in steps for number in step["messages"]})
        assert looks == trial["look_steps"]
        assert numbered == list(range(len(trial["messages"])))
        assert steps[-1]["action"] == "end"
        assert steps[-1]["trail_index"] == len(trial["trail"]) - 1


def test_a_rated_trial_shows_the_ratings_at_the_start_and_steps_at_each_look(
    tmp_path: Path,
) -> None:
    scripted_run(tmp_path / "results.json", [], design="rated")

    replay = export(tmp_path, tmp_path / "results.json")

    rated = [trial for trial in replay["trials"] if trial["searcher"] == "rated agent"]
    assert len(rated) == HOUSES
    for trial in rated:
        steps = trial["steps"]
        assert steps[0]["messages"] == list(range(len(trial["messages"])))
        assert [step["trail_index"] for step in steps if step["action"] == "look"] == trial[
            "look_steps"
        ]
        assert trial["targets"]


def test_a_moved_target_is_drawn_at_its_new_place(tmp_path: Path) -> None:
    results = scripted_run(tmp_path / "results.json", ["--find-again", "--moved", "--memory"])

    replay = export(tmp_path, tmp_path / "results.json")

    houses = list(read_houses(SAMPLE_FILE))
    moved_trials = [
        (record, drawn)
        for record, drawn in zip(results["trials"], replay["trials"], strict=True)
        if record["moves"]
    ]
    assert moved_trials
    for record, drawn in moved_trials:
        old = {
            item.id: [round(item.position.x, 3), round(item.position.y, 3)]
            for item in houses[int(record["house_index"])].items
        }
        for move in record["moves"]:
            assert [round(value, 3) for value in move["position"]] in drawn["targets"]
            assert old[move["id"]] not in drawn["targets"]


def test_the_export_refuses_a_trail_that_the_tool_calls_do_not_give(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    results = scripted_run(out, [])
    for trial in model_trials(results["trials"]):
        trial["trail"] = trial["trail"][:1]
    out.write_text(json.dumps(results), encoding="utf-8")

    with pytest.raises(SystemExit):
        export(tmp_path, out)

    assert "the trail has no point at" in capsys.readouterr().err


def test_an_out_file_from_before_the_failures_and_the_memory_gets_empty_fields(
    tmp_path: Path,
) -> None:
    out = tmp_path / "results.json"
    results = scripted_run(out, [])
    for key in ("faults", "find_again", "memory"):
        del results[key]
    for trial in results["trials"]:
        del trial["faults_met"]
        del trial["sightings"]
    out.write_text(json.dumps(results), encoding="utf-8")

    replay = export(tmp_path, out)

    assert not replay["faults"]
    assert not replay["memory"]
    assert all(trial["faults_met"] == {} for trial in replay["trials"])
    assert all(trial["sightings"] == [] for trial in replay["trials"])


ROW_SCRIPT: list[Turn] = [
    ["A desk lamp stands on a desk. First I look.", LOOK],
    [ToolCall("name_area", {"area": "Area_1", "room_kind": "kitchen"})],
    [ToolCall("go_to", {"place": "Frontier_2"}), LOOK],
    [ToolCall("go_to", {"place": "Frontier_6"})],
    [LOOK, LOOK],
    [ToolCall("report_found", {"name": "DeskLamp_1"})],
    [ToolCall("go_to", {"place": "CounterTop_1"})],
    [LOOK, LOOK],
    [ToolCall("report_found", {"name": "Toaster_1"})],
    [LOOK, LOOK],
    [ToolCall("report_found", {"name": "CreditCard_1"})],
]


def row_run(out: Path) -> Record:
    return once(("row",), out, lambda: run_row(out))


def run_row(out: Path) -> None:
    run_the_evals(
        [
            str(SAMPLE_FILE),
            "--houses",
            str(HOUSES),
            "--tasks-per-house",
            "1",
            "--row",
            "3",
            "--agent",
            "--out",
            str(out),
        ],
        lambda _: ScriptedModel([[ToolCall("give_up", {"reason": "No."})]] * 6 + ROW_SCRIPT),
    )


def test_a_row_replay_has_format_3_and_only_what_the_car_saw(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    results = row_run(out)

    replay = export(tmp_path, out)

    assert replay["replay_format"] == 3
    assert replay["mode"] == "unknown_home"
    assert replay["cell_size_m"] == 0.25
    assert "houses" not in replay
    assert [trial["searcher"] for trial in replay["trials"]] == [
        record["searcher"] for record in results["rows"]
    ]
    for trial in replay["trials"]:
        assert set(trial) == {
            "house_index",
            "start",
            "seed",
            "searcher",
            "repeat",
            "keeps_notes",
            "trail",
            "scans",
            "walls",
            "finds",
            "steps",
        }
        assert all(
            set(area) == {"id", "point"} for step in trial["steps"] for area in step["areas"]
        )


def test_the_export_refuses_a_row_whose_scans_have_no_walls(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "rows.json"
    results = row_run(out)
    for row in results["rows"]:
        row["scans"] = [[index, cells] for index, cells, _ in row["scans"]]
    out.write_text(json.dumps(results), encoding="utf-8")

    with pytest.raises(SystemExit):
        export(tmp_path, out)

    assert "older than decision 0040" in capsys.readouterr().err


def test_the_steps_of_a_row_follow_the_trail_and_the_looks_find_by_find(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    results = row_run(out)

    replay = export(tmp_path, out)

    for record, trial in zip(results["rows"], replay["trials"], strict=True):
        steps = trial["steps"]
        indices = [step["trail_index"] for step in steps]
        assert indices == sorted(indices)
        assert [step["find"] for step in steps] == sorted(step["find"] for step in steps)
        looks = [step["trail_index"] for step in steps if step["action"] == "look"]
        assert looks == record["look_steps"]
        assert all(step["areas"] for step in steps)
        assert all(step["seen"] == [] for step in steps if step["action"] != "look")


def test_each_look_step_holds_what_the_look_of_the_car_returned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    returned: list[list[tuple[str, float, float]]] = []
    look_of_the_car = MappingWorld.look_around

    def recording(world: MappingWorld) -> tuple[Detection, ...]:
        seen = look_of_the_car(world)
        returned.append(
            sorted(
                (thing.kind, round(thing.position.x, 3), round(thing.position.y, 3))
                for thing in seen
            )
        )
        return seen

    monkeypatch.setattr(MappingWorld, "look_around", recording)
    out = tmp_path / "rows.json"
    run_row(out)
    monkeypatch.undo()

    replay = export(tmp_path, out)

    exported = [
        sorted((thing["kind"], *thing["position"]) for thing in step["seen"])
        for trial in replay["trials"]
        for step in trial["steps"]
        if step["action"] == "look"
    ]
    assert len(returned) > 10
    assert exported == returned
    furniture = {
        thing["kind"]: thing["furniture"]
        for trial in replay["trials"]
        for step in trial["steps"]
        for thing in step["seen"]
    }
    assert furniture["Sofa"]
    assert not furniture["CreditCard"]


def first_scans(trial: Record) -> dict[tuple[int, int], int]:
    first: dict[tuple[int, int], int] = {}
    for number, scanned in enumerate(trial["scans"]):
        for column, row, _ in scanned["cells"]:
            first.setdefault((column, row), number)
    return first


def distance_to_piece(point: Point2D, piece: list[float]) -> float:
    x1, y1, x2, y2 = piece[:4]
    dx, dy = x2 - x1, y2 - y1
    along = min(1.0, max(0.0, ((point.x - x1) * dx + (point.y - y1) * dy) / (dx * dx + dy * dy)))
    return point.distance_to(Point2D(x1 + along * dx, y1 + along * dy))


def test_a_wall_piece_shows_at_the_first_scan_that_sees_a_cell_next_to_it(
    tmp_path: Path,
) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    for trial in replay["trials"]:
        first = first_scans(trial)
        assert trial["walls"]
        for piece in trial["walls"]:
            x1, y1, x2, y2, shown = piece
            assert 0 < math.dist((x1, y1), (x2, y2)) <= CELL + 0.002
            near = [
                number
                for (column, row), number in first.items()
                if abs((column + 0.5) * CELL - (x1 + x2) / 2) < 2 * CELL
                and abs((row + 0.5) * CELL - (y1 + y2) / 2) < 2 * CELL
                and distance_to_piece(Point2D((column + 0.5) * CELL, (row + 0.5) * CELL), piece)
                <= CELL + 0.002
            ]
            assert shown in near


def test_a_wall_piece_shows_only_for_a_cell_of_a_room_whose_outline_holds_it() -> None:
    script = load_the_script()
    house = list(read_houses(SAMPLE_FILE))[1]
    grid = NavGrid(house)
    behind_a_wall = (22, 65)
    assert grid.room_of(behind_a_wall) == "room|4"

    walls = script.row_walls(house, grid, [{"trail_index": 0, "cells": [[*behind_a_wall, "a"]]}])

    pieces = [wall[:4] for wall in walls]
    assert [5.25, 16.549, 5.5, 16.549] not in pieces
    assert [5.516, 16.25, 5.516, 16.5] in pieces
    assert [5.516, 16.549, 5.75, 16.549] in pieces


def test_at_the_end_of_a_row_each_wall_next_to_a_seen_cell_is_shown(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    houses = list(read_houses(SAMPLE_FILE))
    walls_checked = 0
    for trial in replay["trials"]:
        grid = NavGrid(houses[int(trial["house_index"])])
        pieces = [
            (Point2D(x1, y1), Point2D(x2, y2), (x1 + x2) / 2, (y1 + y2) / 2)
            for x1, y1, x2, y2, _ in trial["walls"]
        ]
        for cell in first_scans(trial):
            for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                neighbour = (cell[0] + step[0], cell[1] + step[1])
                if grid.can_pass(cell, neighbour):
                    continue
                here, there = grid.centre(cell), grid.centre(neighbour)
                walls_checked += 1
                assert any(
                    step_crosses_segment(here, there, start, end)
                    for start, end, mid_x, mid_y in pieces
                    if abs(mid_x - here.x) < CELL and abs(mid_y - here.y) < CELL
                ), (cell, neighbour)
    assert walls_checked > 100


def test_no_wall_piece_lies_across_an_opening(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    houses = list(read_houses(SAMPLE_FILE))
    for trial in replay["trials"]:
        for opening in houses[int(trial["house_index"])].openings:
            length = opening.start.distance_to(opening.end)
            ux = (opening.end.x - opening.start.x) / length
            uy = (opening.end.y - opening.start.y) / length
            for x1, y1, x2, y2, _ in trial["walls"]:
                off_line = [
                    abs((x - opening.start.x) * uy - (y - opening.start.y) * ux)
                    for x, y in ((x1, y1), (x2, y2))
                ]
                if max(off_line) > 0.002:
                    continue
                along = sorted(
                    (x - opening.start.x) * ux + (y - opening.start.y) * uy
                    for x, y in ((x1, y1), (x2, y2))
                )
                overlap = min(along[1], length) - max(along[0], 0.0)
                assert overlap <= 0.002


def test_each_seen_cell_has_the_area_of_its_room_for_the_whole_row(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    houses = list(read_houses(SAMPLE_FILE))
    for trial in replay["trials"]:
        grid = NavGrid(houses[int(trial["house_index"])])
        area_of_cell = {
            (column, row): area
            for scanned in trial["scans"]
            for column, row, area in scanned["cells"]
        }
        rooms = {area: grid.room_of(cell) for cell, area in area_of_cell.items()}
        assert len(area_of_cell) == sum(len(scanned["cells"]) for scanned in trial["scans"])
        assert len(set(rooms.values())) == len(rooms)
        assert all(grid.room_of(cell) == rooms[area] for cell, area in area_of_cell.items())
        for step in trial["steps"]:
            for area in step["areas"]:
                cell = grid.cell_of(Point2D(*area["point"]))
                assert area_of_cell[cell] == area["id"]


def test_a_model_row_names_an_area_with_the_message_of_its_call_and_keeps_the_map_growing(
    tmp_path: Path,
) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    trial = next(
        trial
        for trial in replay["trials"]
        if trial["searcher"] == "model agent" and trial["house_index"] == 2
    )
    first = trial["finds"][0]
    assert first["labels"] == [{"area": "area_1", "kind": "Kitchen", "message": 3}]
    assert first["messages"][3]["lines"] == [
        {"label": "model calls", "text": 'name_area(area="Area_1", room_kind="kitchen")'}
    ]
    assert [find["labels"] for find in trial["finds"][1:]] == [[], []]
    areas = [len(step["areas"]) for step in trial["steps"]]
    assert areas == sorted(areas)
    assert areas[-1] > areas[0]
    assert [find["outcome"] for find in trial["finds"]] == ["success"] * 3
    assert first["messages"][1]["lines"][0] == {
        "label": "model",
        "text": "A desk lamp stands on a desk. First I look.",
    }
    assert all(
        index < len(trial["finds"][step["find"]]["messages"])
        for step in trial["steps"]
        for index in step["messages"]
    )
    assert first["targets"]
    drive = next(step for step in trial["steps"] if step["place"] == "Frontier_2")
    assert any(
        max(abs(drive["goal"][0] - frontier[0]), abs(drive["goal"][1] - frontier[1])) <= 0.0051
        for step in trial["steps"]
        for frontier in step["frontiers"]
    )


def test_each_message_of_a_find_belongs_to_one_step_and_a_result_to_the_last_of_its_calls(
    tmp_path: Path,
) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    for trial in model_trials(replay["trials"]):
        for number, find in enumerate(trial["finds"]):
            listed = sorted(
                message
                for step in trial["steps"]
                if step["find"] == number
                for message in step["messages"]
            )
            assert listed == list(range(len(find["messages"])))
    trial = next(trial for trial in model_trials(replay["trials"]) if trial["house_index"] == 2)
    drive = next(
        index for index, step in enumerate(trial["steps"]) if step["place"] == "Frontier_2"
    )
    drive_step, look_step = trial["steps"][drive : drive + 2]
    assert look_step["action"] == "look"
    messages = trial["finds"][0]["messages"]
    assert [messages[number]["lines"][0]["label"] for number in drive_step["messages"]] == [
        "model calls"
    ]
    assert [len(messages[number]["lines"]) for number in look_step["messages"]] == [2]
    assert messages[look_step["messages"][0]]["lines"][1]["text"].startswith("The car sees")


def test_the_last_words_of_the_harness_are_not_words_of_the_model(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    row_run(out)

    replay = export(tmp_path, out)

    messages = [
        message
        for trial in model_trials(replay["trials"])
        for find in trial["finds"]
        for message in find["messages"]
    ]
    harness = {"role": "harness", "lines": [{"label": "harness", "text": HARNESS_END}]}
    assert harness in messages
    assert all(
        line["text"] != HARNESS_END
        for message in messages
        if message["role"] == "assistant"
        for line in message["lines"]
    )


def test_a_drive_finds_the_point_of_its_place_as_the_tool_reads_the_name() -> None:
    script = load_the_script()
    result = {
        "toolUseId": "a",
        "status": "success",
        "content": [{"text": "Frontier_2 (9.62, 8.62)"}],
    }
    transcript = [{"role": "user", "content": [{"toolResult": result}]}]

    assert script.place_position(transcript, 0, " frontier_2 ") == [9.62, 8.62]
    assert script.place_position(transcript, 0, "Frontier_20") is None


def test_the_agent_with_no_notes_shows_no_room_names_from_an_earlier_find(tmp_path: Path) -> None:
    out = tmp_path / "rows.json"
    give_up = [ToolCall("give_up", {"reason": "No."})]
    one_row = [
        [LOOK, ToolCall("name_area", {"area": "Area_1", "room_kind": "Bathroom"})],
        give_up,
        give_up,
        give_up,
    ]
    arguments = [str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1", "--row", "3"]
    run_the_evals(
        [*arguments, "--agent", "--no-notes", "--out", str(out)],
        lambda _: ScriptedModel(one_row * 2),
    )

    replay = export(tmp_path, out)

    assert [(trial["searcher"], trial["keeps_notes"]) for trial in replay["trials"]] == [
        ("nearest place first", True),
        ("model agent", True),
        ("model agent, no notes", False),
    ]
    for trial in replay["trials"][1:]:
        assert trial["finds"][0]["labels"] == [{"area": "area_1", "kind": "Bathroom", "message": 1}]
        assert trial["finds"][1]["labels"] == []


def test_the_fixture_of_the_home_replay_app_is_the_export_of_the_demo_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "path", [str(REPO_ROOT / "scripts"), *sys.path])
    spec = importlib.util.spec_from_file_location("make_demo_replay", DEMO_SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)

    written = demo.demo_replay()

    assert written == DEMO_FIXTURE.read_text(encoding="utf-8"), (
        "The fixture is old. Run: uv run poe demo-replay"
    )
    assert demo.demo_views(written) == DEMO_VIEWS_FIXTURE.read_text(encoding="utf-8"), (
        "The views fixture is old. Run: uv run poe demo-replay"
    )
    replay = json.loads(written)
    model = next(trial for trial in replay["trials"] if trial["searcher"] == "model agent")
    assert [find["outcome"] for find in model["finds"]] == ["success"] * 3
