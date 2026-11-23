import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "claude_session_start.py"
ADDED_TO_CONTEXT = 0
SHOWN_TO_USER = 2


def run_hook(home: Path) -> subprocess.CompletedProcess[str]:
    environment = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    return subprocess.run(  # noqa: S603
        [sys.executable, str(SCRIPT)],
        env=environment,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def install_pstack(home: Path, plugin: Path) -> tuple[Path, Path]:
    adapter = plugin / "docs" / "harness" / "claude-code.md"
    skill = plugin / "skills" / "poteto-mode" / "SKILL.md"
    for path in (adapter, skill):
        path.parent.mkdir(parents=True)
        path.write_text("text", encoding="utf-8")
    entry = {"projectPath": str(REPO_ROOT), "installPath": str(plugin)}
    installed = {"plugins": {"pstack@cursor-plugins": [entry]}}
    plugins_folder = home / ".claude" / "plugins"
    plugins_folder.mkdir(parents=True)
    (plugins_folder / "installed_plugins.json").write_text(json.dumps(installed), encoding="utf-8")
    return adapter, skill


def test_hook_tells_the_model_to_follow_poteto_mode_for_every_task(tmp_path: Path) -> None:
    home = tmp_path / "home"
    adapter, skill = install_pstack(home, tmp_path / "pstack")
    result = run_hook(home)
    assert result.returncode == ADDED_TO_CONTEXT, result.stderr
    assert str(adapter) in result.stdout
    assert str(skill) in result.stdout
    assert "turned on poteto mode for every task" in result.stdout
    assert "follow them for every task in this session" in result.stdout


def test_hook_shows_an_error_when_pstack_is_not_installed(tmp_path: Path) -> None:
    result = run_hook(tmp_path)
    assert result.returncode == SHOWN_TO_USER
    assert result.stdout == ""
