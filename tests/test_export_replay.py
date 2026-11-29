import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from car_agent import ScriptedModel, ToolCall
from car_evals.cli import main as run_the_evals
from car_sim import read_houses

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "export_replay.py"
SAMPLE_FILE = REPO_ROOT / "packages" / "sim" / "tests" / "data" / "procthor_sample.jsonl"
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

type Record = dict[str, Any]


def load_the_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_replay", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def scripted_run(out: Path, options: list[str], design: str = "loop") -> Record:
    script = ONE_SEARCH if design == "loop" else [[ToolCall("give_ratings", {"ratings": {}})]]
    arguments = [str(SAMPLE_FILE), "--houses", str(HOUSES), "--tasks-per-house", "1"]
    run_the_evals(
        [*arguments, *options, "--agent", "--design", design, "--out", str(out)],
        lambda _: ScriptedModel(script * 20),
    )
    return json.loads(out.read_text(encoding="utf-8"))


def export(tmp_path: Path, results: Path) -> Record:
    replay = tmp_path / "replay.json"
    load_the_script().main([str(SAMPLE_FILE), str(results), str(replay)])
    return json.loads(replay.read_text(encoding="utf-8"))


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
            item["name"]: item["position"] for item in houses[trial["house_index"]]["furniture"]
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
