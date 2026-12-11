import hashlib
import json
import subprocess
import sys
from functools import cache
from pathlib import Path

CHECK_COMMAND = ("uv", "run", "poe", "check-quick")
FAILURE_MESSAGE = b"uv run poe check-quick failed. Fix these failures before you finish.\n"
OUTPUT_TAIL_LINES = 80
ALLOW_STOP = 0
BLOCK_STOP = 2


@cache
def repo_root() -> Path:
    top = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], check=True, capture_output=True, text=True
    ).stdout
    return Path(top.strip())


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=repo_root(), check=True, capture_output=True).stdout


def working_tree_fingerprint() -> str:
    digest = hashlib.sha256(git("rev-parse", "HEAD"))
    digest.update(git("diff", "HEAD", "--binary"))
    untracked = git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0")
    for name in filter(None, untracked):
        digest.update(b"\0" + name + b"\0")
        path = repo_root() / name.decode()
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


def git_file(name: str) -> Path:
    return repo_root() / git("rev-parse", "--git-path", name).decode().strip()


def pass_file() -> Path:
    return git_file("claude-stop-check-pass")


def turn_start_file(session_id: str) -> Path:
    safe_id = "".join(c for c in session_id if c.isalnum() or c == "-")
    return git_file(f"claude-turn-start-{safe_id}")


def read_fingerprint(path: Path) -> str | None:
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8").strip()


def record_turn_start(session_id: str) -> int:
    turn_start_file(session_id).write_text(working_tree_fingerprint() + "\n", encoding="utf-8")
    return ALLOW_STOP


def main() -> int:
    session_id = str(json.loads(sys.stdin.read() or "{}").get("session_id", ""))
    if sys.argv[1:] == ["turn-start"]:
        return record_turn_start(session_id)

    if not git("status", "--porcelain"):
        return ALLOW_STOP

    fingerprint = working_tree_fingerprint()
    if fingerprint in (
        read_fingerprint(pass_file()),
        read_fingerprint(turn_start_file(session_id)),
    ):
        return ALLOW_STOP

    check = subprocess.run(
        CHECK_COMMAND,
        cwd=repo_root(),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if check.returncode == 0:
        pass_file().write_text(fingerprint + "\n", encoding="utf-8")
        return ALLOW_STOP

    tail = b"\n".join(check.stdout.splitlines()[-OUTPUT_TAIL_LINES:])
    sys.stderr.buffer.write(FAILURE_MESSAGE + tail + b"\n")
    sys.stderr.buffer.flush()
    return BLOCK_STOP


if __name__ == "__main__":
    sys.exit(main())
