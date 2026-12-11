import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "claude_stop_check.py"
ALLOW_STOP = 0
BLOCK_STOP = 2
SESSION = json.dumps({"session_id": "session-1"})


def run_hook(repo: Path, *args: str) -> int:
    return subprocess.run(  # noqa: S603
        [sys.executable, str(SCRIPT), *args],
        cwd=repo,
        input=SESSION,
        check=False,
        capture_output=True,
        text=True,
    ).returncode


def dirty_repo(tmp_path: Path) -> Path:
    git = ("git", "-C", str(tmp_path))
    subprocess.run([*git, "init", "-q"], check=True)  # noqa: S603
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    subprocess.run([*git, "add", "."], check=True)  # noqa: S603
    commit = [*git, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"]
    subprocess.run(commit, check=True)  # noqa: S603
    (tmp_path / "notes.txt").write_text("the owner's edit", encoding="utf-8")
    return tmp_path


def test_a_turn_that_changes_no_file_skips_the_check(tmp_path: Path) -> None:
    repo = dirty_repo(tmp_path)
    assert run_hook(repo, "turn-start") == ALLOW_STOP
    assert run_hook(repo) == ALLOW_STOP


def test_a_turn_that_changes_a_file_runs_the_check(tmp_path: Path) -> None:
    repo = dirty_repo(tmp_path)
    run_hook(repo, "turn-start")
    (repo / "notes.txt").write_text("the agent's edit", encoding="utf-8")
    assert run_hook(repo) == BLOCK_STOP


def test_the_stop_hook_runs_lint_and_types_and_no_tests() -> None:
    with (ROOT / "pyproject.toml").open("rb") as file:
        tasks = tomllib.load(file)["tool"]["poe"]["tasks"]
    steps = " ".join(str(step) for step in tasks["check-quick"]["sequence"])
    assert '"check-quick"' in SCRIPT.read_text(encoding="utf-8")
    assert "pyright" in steps
    assert "typecheck" in steps
    assert "pytest" not in steps
    assert "vitest" not in steps
