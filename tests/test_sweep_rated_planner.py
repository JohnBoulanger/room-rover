import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from car_agent import FLOOR, K_M, PlaceNames, ScriptedModel, ToolCall
from car_agent.prompt import first_message, room_points
from car_core import Point2D
from car_evals import Trial, known_part
from car_evals.cli import main as run_the_evals
from car_sim import read_houses

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "sweep_rated_planner.py"
SAMPLE_FILE = REPO_ROOT / "packages" / "sim" / "tests" / "data" / "procthor_sample.jsonl"
TASKS = 3


def load_the_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("sweep_rated_planner", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def scripted_rated_run(
    out: Path, house_file: Path = SAMPLE_FILE, condition: str = "furniture"
) -> dict[str, Any]:
    house = next(read_houses(house_file))
    names = PlaceNames()
    first_message(known_part(house), "Mug", Point2D(0.0, 0.0), names)
    rated = names.names() if condition == "furniture" else tuple(room_points(house))
    ratings = {name: (3 * index) % 11 for index, name in enumerate(rated)}
    script = [[ToolCall("give_ratings", {"ratings": ratings})]] * TASKS
    arguments = [str(house_file), "--houses", "1", "--tasks-per-house", str(TASKS)]
    run_the_evals(
        [*arguments, "--condition", condition, "--agent", "--design", "rated", "--out", str(out)],
        lambda _: ScriptedModel(script),
    )
    return json.loads(out.read_text(encoding="utf-8"))


def trail_of(trial: Trial) -> list[list[float]]:
    return [[round(point.x, 3), round(point.y, 3)] for point in trial.trail]


@pytest.mark.slow
@pytest.mark.parametrize(("house_number", "condition"), [(0, "furniture"), (1, "rooms")])
def test_a_replay_with_the_k_and_floor_of_the_run_drives_the_trail_of_the_run(
    tmp_path: Path, house_number: int, condition: str
) -> None:
    house_file = tmp_path / "house.jsonl"
    sample_lines = SAMPLE_FILE.read_text(encoding="utf-8").splitlines(keepends=True)
    house_file.write_text(sample_lines[house_number], encoding="utf-8")
    script = load_the_script()
    results = scripted_rated_run(tmp_path / "results.json", house_file, condition)
    houses = script.read_the_houses(house_file, results)
    the_run = script.Setting("the run", FLOOR, K_M)
    distance_only = script.Setting("distance only", FLOOR, K_M, use_ratings=False)

    replayed = script.replays(results, houses, [the_run, distance_only])

    recorded = [trial for trial in results["trials"] if trial["searcher"] == "rated agent"]
    assert len(recorded) == TASKS
    assert [trail_of(trial) for trial in replayed[0::2]] == [trial["trail"] for trial in recorded]
    assert [trial.spl for trial in replayed[0::2]] == [trial["spl"] for trial in recorded]
    assert [trail_of(trial) for trial in replayed[1::2]] != [trial["trail"] for trial in recorded]


def test_the_sweep_prints_a_row_for_each_pair_and_the_two_reference_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = load_the_script()
    out = tmp_path / "results.json"
    scripted_rated_run(out)
    capsys.readouterr()

    script.main([str(SAMPLE_FILE), str(out)])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "3 rated trials in the file, 3 replayed."
    assert lines[1].startswith("The run: SPL ")
    assert lines[2].split() == ["setting", "success", "SPL", "path", "m"]
    names = [line[:24].strip() for line in lines[3:]]
    assert len(names) == 6 * 5 + 2
    assert "K 1 m, FLOOR 0.5" in names
    assert names[-2:] == ["ratings only", "distance only"]


def test_the_sweep_refuses_a_file_with_no_rated_trial(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    run_the_evals([str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1", "--out", str(out)])

    with pytest.raises(SystemExit):
        load_the_script().main([str(SAMPLE_FILE), str(out)])

    assert "has no trial of the rated agent" in capsys.readouterr().err


def test_the_sweep_refuses_a_run_with_failures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    results = scripted_rated_run(out)
    out.write_text(json.dumps(results | {"faults": True}), encoding="utf-8")

    with pytest.raises(SystemExit):
        load_the_script().main([str(SAMPLE_FILE), str(out)])

    assert "is a --faults run" in capsys.readouterr().err


def test_the_sweep_refuses_a_run_with_memory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    results = scripted_rated_run(out)
    out.write_text(json.dumps(results | {"memory": True}), encoding="utf-8")

    with pytest.raises(SystemExit):
        load_the_script().main([str(SAMPLE_FILE), str(out)])

    assert "is a --memory run" in capsys.readouterr().err


def test_the_sweep_refuses_a_run_with_moved_objects(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    results = scripted_rated_run(out)
    out.write_text(json.dumps(results | {"moved": True}), encoding="utf-8")

    with pytest.raises(SystemExit):
        load_the_script().main([str(SAMPLE_FILE), str(out)])

    assert "is a --moved run" in capsys.readouterr().err
