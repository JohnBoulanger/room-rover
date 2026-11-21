import json
import re
import tomllib
from pathlib import Path
from typing import Any, cast

REPO_ROOT = Path(__file__).resolve().parent.parent
STACK_FILE = REPO_ROOT / "docs" / "stack.toml"
PACKAGE_FILES = sorted((REPO_ROOT / "packages").glob("*/pyproject.toml"))
MIN_WHY_LENGTH = 20


def load_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as file:
        return tomllib.load(file)


def normalise(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_name(requirement: str) -> str:
    match = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", requirement.strip())
    assert match is not None, f"Cannot read a package name from {requirement!r}."
    return normalise(match.group(0))


def stack_section(section: str) -> dict[str, dict[str, Any]]:
    return cast("dict[str, dict[str, Any]]", load_toml(STACK_FILE).get(section, {}))


def difference_message(used: set[str], documented: set[str]) -> str:
    missing = sorted(used - documented)
    stale = sorted(documented - used)
    return f"docs/stack.toml is out of date. Missing entries: {missing}. Stale entries: {stale}."


def workspace_package_names() -> set[str]:
    return {normalise(load_toml(path)["project"]["name"]) for path in PACKAGE_FILES}


def direct_python_dependencies() -> set[str]:
    requirements: list[str] = list(
        load_toml(REPO_ROOT / "pyproject.toml")["dependency-groups"]["dev"]
    )
    for path in PACKAGE_FILES:
        requirements.extend(load_toml(path)["project"].get("dependencies", []))
    names = {requirement_name(requirement) for requirement in requirements}
    return names - workspace_package_names()


def direct_web_dependencies() -> set[str]:
    package_json = REPO_ROOT / "web" / "package.json"
    if not package_json.exists():
        return set()
    manifest = json.loads(package_json.read_text(encoding="utf-8"))
    return set(manifest.get("dependencies", {})) | set(manifest.get("devDependencies", {}))


def test_every_python_dependency_has_a_reason() -> None:
    used = direct_python_dependencies()
    documented = set(stack_section("python"))
    assert used == documented, difference_message(used, documented)


def test_every_web_dependency_has_a_reason() -> None:
    used = direct_web_dependencies()
    documented = set(stack_section("web"))
    assert used == documented, difference_message(used, documented)


def test_every_reason_is_a_real_sentence() -> None:
    for section in ("python", "web"):
        for name, entry in stack_section(section).items():
            why = entry.get("why")
            assert isinstance(why, str), f"[{section}.{name}] needs a 'why' string."
            assert len(why.strip()) >= MIN_WHY_LENGTH, f"[{section}.{name}] 'why' is too short."


def test_core_has_no_runtime_dependencies() -> None:
    core = load_toml(REPO_ROOT / "packages" / "core" / "pyproject.toml")
    assert core["project"].get("dependencies", []) == []
