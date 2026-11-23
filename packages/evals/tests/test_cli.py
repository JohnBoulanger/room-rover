import json
import runpy
import sys
from pathlib import Path

import pytest
from car_evals.cli import main

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
BASELINE_NAMES = ["random room order", "nearest room first", "perfect searcher"]


def test_the_command_prints_one_row_for_each_baseline(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main([str(SAMPLE_FILE), "--houses", "2", "--tasks-per-house", "1"])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "2 tasks in 2 houses"
    assert lines[1].split() == [
        "searcher",
        "trials",
        "success",
        "SPL",
        "false",
        "find",
        "path",
        "m",
        "time",
        "s",
        "looks",
    ]
    assert [line[:20].strip() for line in lines[2:]] == BASELINE_NAMES
    assert lines[4].split()[2:6] == ["2", "100.0%", "1.000", "0.0%"]


def test_the_command_writes_each_trial_with_its_trail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "results.json"

    main([str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "2", "--out", str(out)])

    result = json.loads(out.read_text(encoding="utf-8"))
    assert capsys.readouterr().out.startswith("2 tasks in 1 houses\n")
    assert [summary["searcher"] for summary in result["summaries"]] == BASELINE_NAMES
    assert len(result["trials"]) == 2 * len(BASELINE_NAMES)
    for trial in result["trials"]:
        assert trial["house_index"] == 0
        assert trial["kind"] == "find_one"
        assert trial["outcome"] == "success"
        assert trial["trail"][0] == trial["start"]
        assert trial["look_steps"][-1] == len(trial["trail"]) - 1
        assert 0.0 < trial["spl"] <= 1.0


def test_the_package_runs_as_a_module(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys, "argv", ["car_evals", str(SAMPLE_FILE), "--houses", "1", "--tasks-per-house", "1"]
    )

    runpy.run_module("car_evals", run_name="__main__")

    assert capsys.readouterr().out.startswith("1 tasks in 1 houses\n")
