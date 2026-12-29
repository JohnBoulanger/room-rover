import html
import importlib.util
import json
import re
import socket
import subprocess
import tokenize
import tomllib
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any, cast

import pytest
from pytest_socket import SocketConnectBlockedError

REPO_ROOT = Path(__file__).resolve().parent.parent
STACK_FILE = REPO_ROOT / "docs" / "stack.toml"
PACKAGE_FILES = sorted((REPO_ROOT / "packages").glob("*/pyproject.toml"))
PERCEPTION_FILE = REPO_ROOT / "perception" / "pyproject.toml"
NODE_PACKAGE_FILES = {
    "viewer": REPO_ROOT / "viewer" / "home-replay" / "package.json",
    "demo": REPO_ROOT / "demo" / "package.json",
}
MIN_WHY_LENGTH = 20

COMMENT_FREE_FOLDERS = ("packages", "tests")
ALLOWED_COMMENT = re.compile(
    r"pyright: ignore\[[A-Za-z, ]+\]|noqa(: [A-Z0-9, ]+)?|type: ignore(\[[a-z, -]+\])?"
)
NO_COMMENTS_MESSAGE = (
    "Comments are not allowed in Python code. Put the reason in a clearer name, a type, a test, "
    "or docs/conventions.md. A tool directive such as '# pyright: ignore[rule]' must stand "
    "alone, with no other text."
)

MAP_EXTENSIONS = frozenset(
    {
        ".pgm",
        ".pcd",
        ".ply",
        ".db3",
        ".mcap",
        ".bag",
        ".posegraph",
        ".data",
        ".pbstream",
    }
)
MEDIA_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".heic",
        ".bmp",
        ".tif",
        ".tiff",
        ".wav",
        ".mp3",
        ".flac",
        ".m4a",
        ".ogg",
        ".mp4",
        ".mov",
        ".webm",
        ".avi",
        ".mkv",
    }
)
MEDIA_FOLDERS = ("docs/images/",)
HOME_DATA_MESSAGE = (
    "Map and bag files are never allowed. Images, audio, and video are allowed only in "
    "docs/images/. Recordings of the home must never enter the repository."
)

DOCS_FOLDER = REPO_ROOT / "docs"
DOC_SUFFIXES = frozenset({".md", ".html"})
NOT_NAMED_IN_DOCS_MESSAGE = (
    "Each package and each script must be named in docs/: in a decision record, the conventions "
    "file, the dev log, or a learning page. Then the owner can find what it does."
)

DECISION_FOLDER = DOCS_FOLDER / "decisions"
DECISION_FILE_NAME = re.compile(r"[0-9]{4}-[a-z0-9-]+\.md")
DECISION_TITLE_LINE = re.compile(r"# (?P<number>[0-9]{4}) \S.*")
DECISION_STATUS_LINE = re.compile(
    r"Status: (proposed|accepted|superseded)\. "
    r"Date: (?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})\. "
    r"Area: (?P<area>\S+)\."
)
STATUS_LINE_FORM = "Status: <proposed|accepted|superseded>. Date: <YYYY-MM-DD>. Area: <area>."
DECISION_AREAS = (
    "hardware",
    "power",
    "firmware",
    "ros",
    "navigation",
    "perception",
    "agent",
    "evals",
    "cloud",
    "tooling",
    "website",
)
DECISION_HEADINGS = ("## Question", "## Decision", "## Options that lost")
TEXT_SECTIONS = ("## Question", "## Decision")
LOST_OPTIONS_SECTION = "## Options that lost"
LOST_OPTION_START = "- **"
LOST_OPTION_LINE = re.compile(r"- \*\*(?P<option>.+?)\*\*(?P<reason>\s*\S.*)")
LOST_OPTION_FORM = "- **<option>** <reason>"
DECISION_NUMBER_MESSAGE = (
    "Decision files are named NNNN-slug.md, for example 0001-hybrid-navigation.md. The numbers "
    "run 0001, 0002, 0003, and so on, with no gap and no duplicate."
)
DECISION_PARTS_MESSAGE = (
    "Each decision record needs a numbered title, a status line, and the sections Question, "
    "Decision, and Options that lost, in that order. Then each record says what lost and why."
)

DEVLOG_FILE = DOCS_FOLDER / "devlog.md"
DEVLOG_ENTRY_HEADING = re.compile(r"## [0-9]{4}-[0-9]{2}-[0-9]{2} \S.*")
PICTURE_LINK = re.compile(r"!\[[^\]]*\]\((?P<target>[^)\s]+)\)")
NO_PICTURE_LINE = re.compile(r"(- )?No picture: \S.*")
DEVLOG_PICTURE_MESSAGE = (
    "Each dev log entry shows its result with a picture from docs/images/. Draw the picture from "
    "the real data or the real run, and look at it before you link it. When an entry has nothing "
    "to show, add the line 'No picture: <reason>.'"
)
BROKEN_PICTURE_MESSAGE = "A picture link points to a file that does not exist."

LEARN_FOLDER = DOCS_FOLDER / "learn"
FILL_SCRIPT = REPO_ROOT / "scripts" / "fill_search_agent_page.py"
LECTURE_PART = re.compile(r'data-lecture="(?P<part>[a-z-]+)"')
LECTURE_PARTS = (
    "purpose",
    "idea",
    "how",
    "under-the-hood",
    "ways-to-run",
    "examples",
    "hands-on",
)
LIST_ITEM = re.compile(r"<li[\s>]")
MAX_LIST_ITEMS = 6
QUIZ_PART = "quiz"
NOT_PROSE = re.compile(r"<(script|style|pre)\b.*?</\1>", re.DOTALL)
HTML_TAG = re.compile(r"<[^>]+>")
LECTURE_SECTION = re.compile(
    r'<section\b[^>]*data-lecture="(?P<part>[a-z-]+)".*?</section>', re.DOTALL
)
MAX_SECTION_WORDS = 400
MAX_PAGE_WORDS = 1100
PAGES_BEFORE_THE_PAGE_LIMIT = frozenset(
    {"house-world.html", "search-agent.html", "unknown-home.html"}
)
CODE_BLOCK = "<pre"
UNDER_THE_HOOD_MARK = 'data-lecture="under-the-hood"'
WAYS_TO_RUN_MARK = 'data-lecture="ways-to-run"'
PAGES_WITH_ANOTHER_FORM = frozenset({"project-map.html", "robot-software-map.html"})
SOURCE_BLOCK = re.compile(
    r'<pre class="code" data-source="(?P<path>[^"]+)">(?P<code>.*?)</pre>', re.DOTALL
)
SOURCE_BLOCK_MESSAGE = (
    "A code block with a data-source mark on a learning page must hold the exact text of that "
    "file. Run 'uv run poe learn' to fill the blocks again, then read the notes below each "
    "changed block and correct them."
)
LECTURE_MESSAGE = (
    "Each learning page is a short lecture in sentences, not in bullet lists. Its sections carry "
    "data-lecture marks in this order: purpose, idea, how, under-the-hood (what the code does "
    "inside), ways-to-run (who calls the part: a test, a baseline, the model, an eval), examples, "
    "hands-on. A quiz is optional, and it is the last section. A page has at most 6 list items, "
    "for example for the hands-on tasks. A section has at most 400 words outside its code blocks, "
    "and the under-the-hood section shows code in a pre block. A page has at most 1,100 words "
    "outside its code blocks, a read of about 5 minutes. The project map and the car "
    "software map have another form."
)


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


def is_allowed_comment(comment: str) -> bool:
    return ALLOWED_COMMENT.fullmatch(comment.removeprefix("#").strip()) is not None


def comment_lines(path: Path) -> list[int]:
    with path.open("rb") as file:
        tokens = list(tokenize.tokenize(file.readline))
    return [
        token.start[0]
        for token in tokens
        if token.type == tokenize.COMMENT and not is_allowed_comment(token.string)
    ]


def files_in_repository() -> list[str]:
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return [path for path in listing.stdout.split("\0") if path]


def file_suffixes(path: str) -> set[str]:
    return {suffix.lower() for suffix in PurePosixPath(path).suffixes}


def is_home_data(path: str) -> bool:
    suffixes = file_suffixes(path)
    is_map = not suffixes.isdisjoint(MAP_EXTENSIONS)
    is_media = not suffixes.isdisjoint(MEDIA_EXTENSIONS)
    return is_map or (is_media and not path.startswith(MEDIA_FOLDERS))


def packages_and_scripts() -> list[str]:
    packages = [f"packages/{path.parent.name}" for path in PACKAGE_FILES]
    scripts = sorted(
        f"scripts/{path.name}" for path in (REPO_ROOT / "scripts").iterdir() if path.is_file()
    )
    return packages + scripts


def docs_text() -> str:
    doc_files = sorted(path for path in DOCS_FOLDER.rglob("*") if path.suffix in DOC_SUFFIXES)
    return "\n".join(path.read_text(encoding="utf-8-sig") for path in doc_files)


def names_whole_path(text: str, path: str) -> bool:
    whole_path = rf"(?<![\w-]){re.escape(path)}(?![\w-])"
    return re.search(whole_path, text) is not None


def repo_path(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def decision_files() -> list[Path]:
    return sorted(path for path in DECISION_FOLDER.iterdir() if path.is_file())


def has_decision_file_name(path: Path) -> bool:
    return DECISION_FILE_NAME.fullmatch(path.name) is not None


def decision_number(path: Path) -> str:
    return path.name[:4]


def has_numbered_title(path: Path, lines: list[str]) -> bool:
    if not lines:
        return False
    title = DECISION_TITLE_LINE.fullmatch(lines[0])
    return title is not None and title.group("number") == decision_number(path)


def find_status_line(lines: list[str]) -> re.Match[str] | None:
    for line in lines:
        status = DECISION_STATUS_LINE.fullmatch(line)
        if status is not None:
            return status
    return None


def is_calendar_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def status_problems(lines: list[str]) -> list[str]:
    status = find_status_line(lines)
    if status is None:
        return [f"it needs the line '{STATUS_LINE_FORM}'"]
    problems: list[str] = []
    if not is_calendar_date(status.group("date")):
        problems.append(f"the date {status.group('date')} is not a real calendar date")
    if status.group("area") not in DECISION_AREAS:
        problems.append(
            f"the area '{status.group('area')}' is not allowed. "
            f"Use one of: {', '.join(DECISION_AREAS)}"
        )
    return problems


def headings_are_in_order(lines: list[str]) -> bool:
    positions = [lines.index(heading) for heading in DECISION_HEADINGS]
    return positions == sorted(positions)


def section_lines(lines: list[str], heading: str) -> list[str]:
    after_heading = lines[lines.index(heading) + 1 :]
    for index, line in enumerate(after_heading):
        if line.startswith("## "):
            return after_heading[:index]
    return after_heading


def has_text(section: list[str]) -> bool:
    return any(line.strip() for line in section)


def lost_option_problems(section: list[str]) -> list[str]:
    options = [line for line in section if line.startswith(LOST_OPTION_START)]
    if not options:
        return [
            f"the section '{LOST_OPTIONS_SECTION}' needs at least one line '{LOST_OPTION_FORM}'"
        ]
    return [
        f"each lost option needs its reason after the bold option, as in '{LOST_OPTION_FORM}'. "
        f"Found: '{option}'"
        for option in options
        if LOST_OPTION_LINE.fullmatch(option) is None
    ]


def section_problems(lines: list[str]) -> list[str]:
    problems = [
        f"the section '{heading}' has no text"
        for heading in TEXT_SECTIONS
        if not has_text(section_lines(lines, heading))
    ]
    problems.extend(lost_option_problems(section_lines(lines, LOST_OPTIONS_SECTION)))
    return problems


def decision_problems(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    problems: list[str] = []
    if not has_numbered_title(path, lines):
        problems.append(f"line 1 must be '# {decision_number(path)} <title>'")
    problems.extend(status_problems(lines))
    missing_headings = [heading for heading in DECISION_HEADINGS if heading not in lines]
    if missing_headings:
        problems.append(f"it needs the headings {missing_headings}")
        return problems
    if not headings_are_in_order(lines):
        problems.append("the headings must come in the order Question, Decision, Options that lost")
    problems.extend(section_problems(lines))
    return problems


def devlog_entries() -> dict[str, list[str]]:
    entries: dict[str, list[str]] = {}
    entry: list[str] | None = None
    for line in DEVLOG_FILE.read_text(encoding="utf-8-sig").splitlines():
        if DEVLOG_ENTRY_HEADING.fullmatch(line):
            entry = entries.setdefault(line, [])
        elif entry is not None:
            entry.append(line)
    return entries


def has_picture_or_reason(entry: list[str]) -> bool:
    return any(
        PICTURE_LINK.search(line) is not None or NO_PICTURE_LINE.fullmatch(line) is not None
        for line in entry
    )


def picture_links() -> list[tuple[Path, str]]:
    documents = [REPO_ROOT / "README.md", *sorted(DOCS_FOLDER.rglob("*.md"))]
    return [
        (document, link.group("target"))
        for document in documents
        for link in PICTURE_LINK.finditer(document.read_text(encoding="utf-8-sig"))
    ]


def lecture_problems(page: Path) -> list[str]:
    text = page.read_text(encoding="utf-8-sig")
    parts = [mark.group("part") for mark in LECTURE_PART.finditer(text)]
    list_items = len(LIST_ITEM.findall(text))
    problems: list[str] = []
    if [part for part in parts if part in LECTURE_PARTS] != list(LECTURE_PARTS):
        problems.append(f"{repo_path(page)} has the marks {parts}")
    if QUIZ_PART in parts and parts[-1] != QUIZ_PART:
        problems.append(f"{repo_path(page)} has a quiz that is not the last section")
    if list_items > MAX_LIST_ITEMS:
        problems.append(f"{repo_path(page)} has {list_items} list items")
    page_words = 0
    for section in LECTURE_SECTION.finditer(NOT_PROSE.sub("", text)):
        words = len(HTML_TAG.sub(" ", section.group(0)).split())
        page_words += words
        if words > MAX_SECTION_WORDS:
            problems.append(
                f"{repo_path(page)} has {words} words outside the code blocks of its "
                f"{section.group('part')} section"
            )
    if page_words > MAX_PAGE_WORDS and page.name not in PAGES_BEFORE_THE_PAGE_LIMIT:
        problems.append(f"{repo_path(page)} has {page_words} words outside its code blocks")
    under_the_hood = text.partition(UNDER_THE_HOOD_MARK)[2].partition(WAYS_TO_RUN_MARK)[0]
    if CODE_BLOCK not in under_the_hood:
        problems.append(f"{repo_path(page)} shows no code in its under-the-hood section")
    return problems


def test_every_python_dependency_has_a_reason() -> None:
    used = direct_python_dependencies()
    documented = set(stack_section("python"))
    assert used == documented, difference_message(used, documented)


def test_every_perception_dependency_has_a_reason() -> None:
    requirements = load_toml(PERCEPTION_FILE)["project"]["dependencies"]
    used = {requirement_name(requirement) for requirement in requirements}
    used -= workspace_package_names()
    documented = set(stack_section("perception"))
    assert used == documented, difference_message(used, documented)


@pytest.mark.parametrize("section", NODE_PACKAGE_FILES)
def test_every_node_dependency_has_a_reason(section: str) -> None:
    file = NODE_PACKAGE_FILES[section]
    package = cast("dict[str, dict[str, str]]", json.loads(file.read_text("utf-8")))
    used = {*package.get("dependencies", {}), *package.get("devDependencies", {})}
    documented = set(stack_section(section))
    assert used == documented, difference_message(used, documented)


def test_every_reason_is_a_real_sentence() -> None:
    entries = [
        (f"{section}.{name}", entry)
        for section in ("python", "perception", *NODE_PACKAGE_FILES)
        for name, entry in stack_section(section).items()
    ]
    for name, entry in entries:
        why = entry.get("why")
        assert isinstance(why, str), f"[{name}] needs a 'why' string."
        assert len(why.strip()) >= MIN_WHY_LENGTH, f"[{name}] 'why' is too short."


def test_core_has_no_runtime_dependencies() -> None:
    core = load_toml(REPO_ROOT / "packages" / "core" / "pyproject.toml")
    assert core["project"].get("dependencies", []) == []


def test_python_code_has_no_comments() -> None:
    python_files = sorted(
        path for folder in COMMENT_FREE_FOLDERS for path in (REPO_ROOT / folder).rglob("*.py")
    )
    offenders = [
        f"{path.relative_to(REPO_ROOT).as_posix()}:{line}"
        for path in python_files
        for line in comment_lines(path)
    ]
    assert offenders == [], f"{NO_COMMENTS_MESSAGE} Found: {offenders}"


def test_home_data_stays_out_of_the_repository() -> None:
    offenders = [path for path in files_in_repository() if is_home_data(path)]
    assert offenders == [], f"{HOME_DATA_MESSAGE} Found: {offenders}"


def test_every_package_and_script_is_named_in_the_docs() -> None:
    text = docs_text()
    missing = [path for path in packages_and_scripts() if not names_whole_path(text, path)]
    assert missing == [], f"{NOT_NAMED_IN_DOCS_MESSAGE} Missing: {missing}"


def test_decision_files_are_numbered_without_gaps() -> None:
    files = decision_files()
    problems = [
        f"{repo_path(path)} does not match NNNN-slug.md"
        for path in files
        if not has_decision_file_name(path)
    ]
    numbered_files = [path for path in files if has_decision_file_name(path)]
    problems.extend(
        f"{repo_path(path)} must have the number {position:04d}"
        for position, path in enumerate(numbered_files, start=1)
        if decision_number(path) != f"{position:04d}"
    )
    assert problems == [], f"{DECISION_NUMBER_MESSAGE} Found: {problems}"


def test_every_decision_has_the_required_parts() -> None:
    problems = [
        f"{repo_path(path)}: {problem}"
        for path in decision_files()
        for problem in decision_problems(path)
    ]
    assert problems == [], f"{DECISION_PARTS_MESSAGE} Found: {problems}"


def test_every_dev_log_entry_has_a_picture_or_says_why_not() -> None:
    entries = devlog_entries()
    missing = [heading for heading, entry in entries.items() if not has_picture_or_reason(entry)]
    assert entries, "The dev log has no dated entries."
    assert missing == [], f"{DEVLOG_PICTURE_MESSAGE} Missing: {missing}"


def test_every_picture_link_points_to_a_file() -> None:
    broken = [
        f"{repo_path(document)}: {target}"
        for document, target in picture_links()
        if not (document.parent / target).is_file()
    ]
    assert broken == [], f"{BROKEN_PICTURE_MESSAGE} Found: {broken}"


def test_every_learning_page_is_a_short_lecture() -> None:
    pages = sorted(
        page for page in LEARN_FOLDER.glob("*.html") if page.name not in PAGES_WITH_ANOTHER_FORM
    )
    problems = [problem for page in pages for problem in lecture_problems(page)]
    assert pages, "docs/learn/ has no lecture page."
    assert problems == [], f"{LECTURE_MESSAGE} Found: {problems}"


def test_a_test_cannot_connect_to_a_host_outside_this_pc() -> None:
    with (
        pytest.warns(UserWarning, match="192.0.2.1"),
        pytest.raises(SocketConnectBlockedError),
    ):
        socket.create_connection(("192.0.2.1", 443), timeout=1)


def test_a_code_block_on_a_learning_page_is_the_code_in_the_repository() -> None:
    stale = [
        f"{repo_path(page)}: {block['path']}"
        for page in sorted(LEARN_FOLDER.glob("*.html"))
        for block in SOURCE_BLOCK.finditer(page.read_text(encoding="utf-8-sig"))
        if html.unescape(block["code"]) != (REPO_ROOT / block["path"]).read_text("utf-8").rstrip()
    ]
    assert stale == [], f"{SOURCE_BLOCK_MESSAGE} Stale: {stale}"


def test_the_search_agent_lesson_shows_the_tool_description_and_the_search_of_the_code() -> None:
    spec = importlib.util.spec_from_file_location("fill_search_agent_page", FILL_SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    page = (LEARN_FOLDER / "search-agent.html").read_text(encoding="utf-8")
    assert script.filled_page(page) == page, (
        "The search agent lesson must show the go_to description and the example search that the "
        "code gives now. Run 'uv run poe learn', then read the page and correct its sentences."
    )
