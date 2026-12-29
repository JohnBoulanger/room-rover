import io
import json
import runpy
import sys
from pathlib import Path

import pytest
from car_agent import ScriptedModel, ToolCall, Turn, bedrock_model
from car_evals.cli import main, region_of
from strands.models import Model

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
FURNITURE_LINE = (
    "Condition: furniture. In it, the known map has the rooms, the doors, and the furniture. "
    "Failures: off. Find again: off. Memory: off. Detector: the 1.5 m sight rule."
)
BASELINE_NAMES = ["random room order", "nearest room first", "perfect searcher"]


def test_the_command_prints_one_row_for_each_baseline(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1"])

    lines = capsys.readouterr().out.splitlines()[1:]
    assert lines[0] == "2 tasks in 2 houses, 1 trials for each task"
    assert lines[1].split() == [
        "searcher",
        "trials",
        "success",
        "pass^k",
        "SPL",
        "false",
        "find",
        "path",
        "m",
        "time",
        "s",
        "looks",
        "calls",
        "tokens",
        "in",
        "tokens",
        "out",
        "cost",
        "$",
    ]
    assert [line[:20].strip() for line in lines[2:]] == BASELINE_NAMES
    assert lines[4].split()[2:7] == ["2", "100.0%", "100.0%", "1.000", "0.0%"]
    assert lines[4].split()[-4:] == ["0.0", "0", "0", "0.0000"]


def test_the_command_writes_each_trial_with_its_trail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main([str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "2", "--out", str(out)])

    result = json.loads(out.read_text(encoding="utf-8"))
    assert capsys.readouterr().out.startswith(
        f"{FURNITURE_LINE}\n2 tasks in 1 houses, 1 trials for each task\n"
    )
    assert result["condition"] == "furniture"
    assert [summary["searcher"] for summary in result["summaries"]] == BASELINE_NAMES
    assert len(result["trials"]) == 2 * len(BASELINE_NAMES)
    for trial in result["trials"]:
        assert trial["repeat"] == 0
        assert trial["house_index"] == 0
        assert trial["kind"] == "find_one"
        assert trial["outcome"] == "success"
        assert trial["model_use"] is None
        assert trial["trail"][0] == trial["start"]
        assert trial["look_steps"][-1] == len(trial["trail"]) - 1
        assert 0.0 < trial["spl"] <= 1.0
        assert trial["faults_met"] == {"blocked": 0, "timed_out": 0, "missed": 0, "phantom": 0}
    assert result["faults"] is False


def test_the_condition_option_rooms_names_the_condition_first_and_writes_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main([str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--condition", "rooms"])
    rooms_lines = capsys.readouterr().out.splitlines()
    main([str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--out", str(out)])
    furniture_lines = capsys.readouterr().out.splitlines()

    assert rooms_lines[0] == (
        "Condition: rooms. In it, the known map has the rooms and the doors, and no furniture. "
        "Failures: off. Find again: off. Memory: off. Detector: the 1.5 m sight rule."
    )
    assert furniture_lines[0] == FURNITURE_LINE
    assert rooms_lines[5] == furniture_lines[5]
    assert rooms_lines[3] != furniture_lines[3]
    assert json.loads(out.read_text(encoding="utf-8"))["condition"] == "furniture"


def test_the_package_runs_as_a_module(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys, "argv", ["car_evals", str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1"]
    )

    runpy.run_module("car_evals", run_name="__main__")

    assert capsys.readouterr().out.startswith(
        f"{FURNITURE_LINE}\n1 tasks in 1 houses, 1 trials for each task\n"
    )


class ModelMaker:
    def __init__(self, tasks: int) -> None:
        self.asked_for: list[str] = []
        self.script: list[Turn] = [[ToolCall("give_up", {"reason": "A test gives up."})]] * tasks

    def __call__(self, model_id: str) -> Model:
        self.asked_for.append(model_id)
        return ScriptedModel(self.script)


def test_the_agent_option_adds_the_model_agent_and_writes_what_the_model_used(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    make_model = ModelMaker(tasks=2)

    main(
        [str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--agent", "--out", str(out)],
        make_model,
    )

    lines = capsys.readouterr().out.splitlines()
    assert make_model.asked_for == ["global.anthropic.claude-haiku-5-5"]
    assert lines[0] == FURNITURE_LINE
    assert lines[1] == (
        "Model agent: global.anthropic.claude-haiku-5-5. Cost bound of one task: 1 trials x "
        "400000 tokens at the output price of US$0.5 for each million tokens = US$0.20. "
        "The run stops before a task when the measured cost plus this bound is above "
        "--max-cost US$10.00."
    )
    assert lines[-2].split()[:4] == ["model", "agent", "2", "0.0%"]
    assert lines[-2].split()[-4:-1] == ["1.0", "1000", "100"]
    assert lines[-1] == "Measured model cost: US$0.0003."
    result = json.loads(out.read_text(encoding="utf-8"))
    model_trials = [trial for trial in result["trials"] if trial["searcher"] == "model agent"]
    assert len(model_trials) == 2
    for trial in model_trials:
        assert trial["outcome"] == "not_found"
        use = trial["model_use"]
        assert (use["stop"], use["model_calls"], use["input_tokens"]) == ("gave_up", 1, 1000)
        assert use["error"] is None
        assert use["cost_usd"] == pytest.approx((1000 * 0.10 + 100 * 0.50) / 1_000_000)
        assert use["transcript"][0]["content"][0]["text"].startswith("Find: ")


def test_model_errors_are_counted_after_the_table_and_written_with_each_trial(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    make_model = ModelMaker(tasks=0)

    main(
        [str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--agent", "--out", str(out)],
        make_model,
    )

    lines = capsys.readouterr().out.splitlines()
    assert lines[-3].split()[:4] == ["model", "agent", "2", "0.0%"]
    assert lines[-1] == (
        "Model trials that stopped with an error: 2. "
        "First error: The script has no turn left for model call 1."
    )
    result = json.loads(out.read_text(encoding="utf-8"))
    model_uses = [trial["model_use"] for trial in result["trials"] if trial["model_use"]]
    assert [(use["stop"], use["error"]) for use in model_uses] == [
        ("error", "The script has no turn left for model call 1."),
        ("error", "The script has no turn left for model call 2."),
    ]


def test_the_design_option_rated_adds_the_rated_agent_to_the_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    make_model = ModelMaker(tasks=0)
    make_model.script = [[ToolCall("give_ratings", {"ratings": {}})]] * 2
    arguments = [str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--agent"]

    main([*arguments, "--design", "rated", "--out", str(out)], make_model)

    lines = capsys.readouterr().out.splitlines()
    assert [line[:20].strip() for line in lines[4:8]] == [*BASELINE_NAMES, "rated agent"]
    assert lines[7].split()[2:4] == ["2", "100.0%"]
    assert lines[7].split()[-4:-1] == ["1.0", "1000", "100"]
    result = json.loads(out.read_text(encoding="utf-8"))
    rated = [trial["model_use"] for trial in result["trials"] if trial["searcher"] == "rated agent"]
    assert [use["stop"] for use in rated] == ["found", "found"]


def test_with_no_design_option_the_agent_is_the_model_agent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(ONE_TASK_WITH_THE_AGENT, ModelMaker(tasks=1))

    assert capsys.readouterr().out.splitlines()[-2].startswith("model agent ")


ONE_TASK_WITH_THE_AGENT = [str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1", "--agent"]
TWO_TASKS_WITH_THE_AGENT = [str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1", "--agent"]


def test_the_show_option_prints_each_message_of_the_model_agent_before_the_table(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([*ONE_TASK_WITH_THE_AGENT, "--show"], ModelMaker(tasks=1))

    lines = capsys.readouterr().out.splitlines()
    table_start = lines.index("1 tasks in 1 houses, 1 trials for each task")
    shown = [line for line in lines[:table_start] if line.startswith("[")]
    assert shown[0].startswith("[user] Find: ")
    assert shown[-3:] == [
        '[model calls] give_up(reason="A test gives up.")',
        "[tool returns] Recorded. The search has ended.",
        "[model] The harness ended the search after an end tool.",
    ]


def test_with_no_show_option_no_message_is_printed(capsys: pytest.CaptureFixture[str]) -> None:
    main(ONE_TASK_WITH_THE_AGENT, ModelMaker(tasks=1))

    assert not [line for line in capsys.readouterr().out.splitlines() if line.startswith("[")]


def test_the_show_option_replaces_a_character_that_the_console_cannot_write(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written = io.BytesIO()
    console = io.TextIOWrapper(written, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)

    main([*ONE_TASK_WITH_THE_AGENT, "--show"], lambda _: ScriptedModel(["Kitchen → hall."]))

    console.flush()
    assert "[model] Kitchen ? hall." in written.getvalue().decode("cp1252").splitlines()


def test_the_region_of_a_bedrock_model_is_the_region_of_its_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "not-a-real-key")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-central-1")

    assert region_of(bedrock_model("global.anthropic.claude-haiku-5-5")) == "eu-central-1"


def test_a_scripted_model_has_no_region_and_the_command_prints_no_region_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert region_of(ScriptedModel([])) is None

    main(ONE_TASK_WITH_THE_AGENT, ModelMaker(tasks=1))

    assert "Region" not in capsys.readouterr().out


def test_one_task_above_the_max_cost_stops_the_run_before_any_model_call(
    capsys: pytest.CaptureFixture[str],
) -> None:
    make_model = ModelMaker(tasks=2)

    with pytest.raises(SystemExit):
        main([*TWO_TASKS_WITH_THE_AGENT, "--max-cost", "0.19"], make_model)

    assert make_model.asked_for == []
    assert "the cost bound of one task US$0.20 is above --max-cost US$0.19" in (
        capsys.readouterr().err
    )


THREE_TASKS_WITH_THE_AGENT = [
    str(SAMPLE_FILE),
    "--houses",
    "3",
    "--tasks-per-house",
    "1",
    "--agent",
    "claude-haiku-4-5",
]


def test_the_run_stops_before_the_task_whose_bound_does_not_fit_in_the_max_cost(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([*THREE_TASKS_WITH_THE_AGENT, "--max-cost", "2.002"], ModelMaker(tasks=2))

    lines = capsys.readouterr().out.splitlines()
    assert lines[2] == "2 tasks in 3 houses, 1 trials for each task"
    assert lines[-3].split()[:3] == ["model", "agent", "2"]
    assert lines[-2] == "Measured model cost: US$0.0030."
    assert lines[-1] == (
        "Stopped before task 3 of 3: the measured cost US$0.0030 plus the bound of one task "
        "US$2.00 is above --max-cost US$2.00."
    )


def test_a_run_that_fits_in_the_max_cost_runs_each_task_and_prints_no_stop_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([*THREE_TASKS_WITH_THE_AGENT, "--max-cost", "2.01"], ModelMaker(tasks=3))

    lines = capsys.readouterr().out.splitlines()
    assert lines[2] == "3 tasks in 3 houses, 1 trials for each task"
    assert lines[-1] == "Measured model cost: US$0.0045."
    assert not [line for line in lines if line.startswith("Stopped")]


def test_a_model_run_writes_one_progress_line_for_each_task_to_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(THREE_TASKS_WITH_THE_AGENT, ModelMaker(tasks=3))

    output = capsys.readouterr()
    assert output.err.splitlines() == [
        "task 1 of 3 done, measured model cost so far US$0.0015",
        "task 2 of 3 done, measured model cost so far US$0.0030",
        "task 3 of 3 done, measured model cost so far US$0.0045",
    ]
    assert "task 1 of 3 done" not in output.out


def test_a_run_with_no_model_agent_writes_no_cost_line(capsys: pytest.CaptureFixture[str]) -> None:
    main([str(SAMPLE_FILE), "--houses", "3", "--tasks-per-house", "1"])

    output = capsys.readouterr()
    assert output.err == ""
    assert "cost:" not in output.out


def test_a_model_with_no_known_price_is_an_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), "--houses", "1", "--agent", "claude-opus-5-5"], ModelMaker(tasks=1))

    assert "No price is known for the model 'claude-opus-5-5'" in capsys.readouterr().err


def test_max_tasks_keeps_only_the_first_tasks(capsys: pytest.CaptureFixture[str]) -> None:
    main([str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "3", "--max-tasks", "2"])

    assert capsys.readouterr().out.splitlines()[1] == "2 tasks in 1 houses, 1 trials for each task"


def test_the_trials_option_runs_each_task_that_many_times(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main(
        [
            str(SAMPLE_FILE),
            "--houses",
            "2",
            "--tasks-per-house",
            "1",
            "--trials",
            "2",
            "--out",
            str(out),
        ]
    )

    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "2 tasks in 2 houses, 2 trials for each task"
    assert [line[20:].split()[0] for line in lines[3:]] == ["4", "4", "4"]
    result = json.loads(out.read_text(encoding="utf-8"))
    repeats = [(trial["searcher"], trial["seed"], trial["repeat"]) for trial in result["trials"]]
    assert len(set(repeats)) == len(repeats) == 2 * 2 * len(BASELINE_NAMES)
    assert {repeat for _, _, repeat in repeats} == {0, 1}


def test_the_trials_option_multiplies_the_cost_bound(capsys: pytest.CaptureFixture[str]) -> None:
    make_model = ModelMaker(tasks=4)

    with pytest.raises(SystemExit):
        main([*TWO_TASKS_WITH_THE_AGENT, "--trials", "2", "--max-cost", "0.39"], make_model)

    output = capsys.readouterr()
    assert "Cost bound of one task: 2 trials x 400000 tokens" in output.out
    assert "= US$0.40." in output.out
    assert "the cost bound of one task US$0.40 is above --max-cost US$0.39" in output.err
    assert make_model.asked_for == []


def test_the_trials_option_runs_the_model_agent_on_each_repeat(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([*TWO_TASKS_WITH_THE_AGENT, "--trials", "2"], ModelMaker(tasks=4))

    assert capsys.readouterr().out.splitlines()[-2].split()[:5] == [
        "model",
        "agent",
        "4",
        "0.0%",
        "0.0%",
    ]


@pytest.mark.parametrize("trials", ["0", "-1"])
def test_fewer_than_one_trial_is_an_error(trials: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), "--houses", "1", "--trials", trials])

    assert "the number of trials must be 1 or more" in capsys.readouterr().err


@pytest.mark.slow
def test_the_faults_option_names_the_failures_first_and_counts_them_after_the_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main([str(SAMPLE_FILE), "--houses", "3", "--trials", "3", "--faults", "--out", str(out)])

    lines = capsys.readouterr().out.splitlines()
    result = json.loads(out.read_text(encoding="utf-8"))
    met = {
        searcher: [
            sum(
                trial["faults_met"][kind]
                for trial in result["trials"]
                if trial["searcher"] == searcher
            )
            for kind in ("blocked", "timed_out", "missed", "phantom")
        ]
        for searcher in BASELINE_NAMES
    }
    assert lines[0] == (
        "Condition: furniture. In it, the known map has the rooms, the doors, and the furniture. "
        "Failures: on (blocked drive 0.1, timeout 0.1, miss 0.2, phantom 0.05). Find again: off. "
        "Memory: off. Detector: the 1.5 m sight rule."
    )
    assert lines[-1] == (
        "Failures met (blocked drives, timeouts, misses, phantoms): "
        + "; ".join(f"{name} {', '.join(map(str, met[name]))}" for name in BASELINE_NAMES)
        + "."
    )
    assert sum(met["random room order"]) > 0
    assert result["faults"] is True


def test_with_no_faults_option_no_failure_line_is_printed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1"])

    assert not [line for line in capsys.readouterr().out.splitlines() if "Failures met" in line]


FIND_AGAIN_LINE = (
    "Find-again tasks: 8 of 9. 1 skipped: the first search saw no other small thing that the car "
    "must drive to see again."
)


def test_the_find_again_option_names_itself_first_and_counts_the_skipped_tasks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main([str(SAMPLE_FILE), "--houses", "3", "--find-again", "--out", str(out)])

    lines = capsys.readouterr().out.splitlines()
    result = json.loads(out.read_text(encoding="utf-8"))
    assert lines[0].endswith(
        "Failures: off. Find again: on. Memory: off. Detector: the 1.5 m sight rule."
    )
    assert lines[1] == FIND_AGAIN_LINE
    assert lines[2] == "8 tasks in 3 houses, 1 trials for each task"
    assert {trial["kind"] for trial in result["trials"]} == {"find_again"}
    assert all(trial["sightings"] == [] for trial in result["trials"])
    assert (result["find_again"], result["memory"]) == (True, False)


def test_the_memory_option_gives_the_sightings_to_the_model_agent_and_not_to_the_baselines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"
    arguments = [*TWO_TASKS_WITH_THE_AGENT, "--find-again"]

    main([*arguments, "--memory", "--out", str(out)], ModelMaker(tasks=1))
    with_memory = capsys.readouterr().out.splitlines()
    main(arguments, ModelMaker(tasks=1))
    without = capsys.readouterr().out.splitlines()

    result = json.loads(out.read_text(encoding="utf-8"))
    sightings = {trial["searcher"]: trial["sightings"] for trial in result["trials"]}
    assert with_memory[0].endswith("Find again: on. Memory: on. Detector: the 1.5 m sight rule.")
    assert without[0].endswith("Find again: on. Memory: off. Detector: the 1.5 m sight rule.")
    assert [line[:20].strip() for line in with_memory[5:9]] == [*BASELINE_NAMES, "model agent"]
    assert with_memory[5:8] == without[5:8]
    assert [sightings[name] for name in BASELINE_NAMES] == [[], [], []]
    assert sightings["model agent"]
    assert {"kind", "position"} == set(sightings["model agent"][0])
    assert result["memory"] is True


def test_the_memory_option_with_no_find_again_option_is_an_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), "--houses", "1", "--memory"])

    assert "--memory needs --find-again" in capsys.readouterr().err


def test_the_moved_option_with_no_find_again_option_is_an_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        main([str(SAMPLE_FILE), "--houses", "1", "--moved"])

    assert "--moved needs --find-again" in capsys.readouterr().err


@pytest.mark.slow
def test_the_moved_option_splits_the_results_and_keeps_the_tasks_that_did_not_move(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    moved_out = tmp_path / "moved.json"
    in_place_out = tmp_path / "in_place.json"
    arguments = [str(SAMPLE_FILE), "--houses", "3", "--find-again"]

    main([*arguments, "--moved", "--out", str(moved_out)])
    with_moves = capsys.readouterr().out.splitlines()
    main([*arguments, "--out", str(in_place_out)])
    in_place = capsys.readouterr().out.splitlines()

    moved = json.loads(moved_out.read_text(encoding="utf-8"))
    kept = json.loads(in_place_out.read_text(encoding="utf-8"))
    assert with_moves[:3] == in_place[:3]
    assert with_moves[-1].startswith(
        "Moved tasks: 6 of 8. Success and SPL on the moved and on the not-moved tasks: "
        "random room order "
    )
    assert not any(line.startswith("Moved tasks") for line in in_place)
    assert (moved["moved"], kept["moved"]) == (True, False)
    assert all(trial["moves"] == [] for trial in kept["trials"])
    moves = [trial["moves"] for trial in moved["trials"] if trial["searcher"] == "perfect searcher"]
    assert [bool(move) for move in moves] == [False, False, True, True, True, True, True, True]
    assert {"id", "kind", "position", "holder_id"} == set(moves[2][0])
    not_moved = [trial for trial in moved["trials"] if not trial["moves"]]
    seeds = {trial["seed"] for trial in not_moved}
    assert not_moved == [trial for trial in kept["trials"] if trial["seed"] in seeds]
