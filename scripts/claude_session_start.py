import json
import sys
from pathlib import Path
from typing import cast

PLUGIN_ID = "pstack@cursor-plugins"
INSTALLED_PLUGINS_FILE = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER_FILE = Path("docs", "harness", "claude-code.md")
SKILL_FILE = Path("skills", "poteto-mode", "SKILL.md")
ADD_TO_CONTEXT = 0
SHOW_ERROR_TO_USER = 2

INSTRUCTION = """\
The pstack plugin is installed for this repository. Its poteto-mode skill and its playbooks are \
available to you. The owner does not require them. Use one when it helps the task.
1. {adapter} maps the Cursor names in pstack skills to Claude Code tools. Read it before you \
follow a pstack skill.
2. {skill} is the poteto-mode skill.
Base directory for this skill: {skill_folder}
The Skill tool refuses this skill, so read the file with the Read tool. Where the skill and a \
CLAUDE.md file conflict, the CLAUDE.md file wins.
"""
NOT_FOUND_MESSAGE = (
    "Poteto mode did not load. The pstack plugin or its poteto-mode skill was not found for "
    "this repository. Run '/plugin install pstack@cursor-plugins' in Claude Code, then start a "
    "new session.\n"
)


def installed_entries() -> list[dict[str, str]]:
    if not INSTALLED_PLUGINS_FILE.is_file():
        return []
    installed = json.loads(INSTALLED_PLUGINS_FILE.read_text(encoding="utf-8"))
    return cast("list[dict[str, str]]", installed.get("plugins", {}).get(PLUGIN_ID, []))


def files_to_read() -> tuple[Path, Path] | None:
    for entry in installed_entries():
        if Path(entry.get("projectPath", REPO_ROOT)) == REPO_ROOT:
            plugin = Path(entry["installPath"])
            return plugin / ADAPTER_FILE, plugin / SKILL_FILE
    return None


def main() -> int:
    files = files_to_read()
    if files is None or not all(path.is_file() for path in files):
        sys.stderr.buffer.write(NOT_FOUND_MESSAGE.encode())
        return SHOW_ERROR_TO_USER
    adapter, skill = files
    instruction = INSTRUCTION.format(adapter=adapter, skill=skill, skill_folder=skill.parent)
    sys.stdout.buffer.write(instruction.encode())
    return ADD_TO_CONTEXT


if __name__ == "__main__":
    sys.exit(main())
