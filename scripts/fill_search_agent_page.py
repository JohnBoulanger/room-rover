"""Fill docs/learn/search-agent.html from the agent code and from one scripted search.

Run it after a change in packages/agent: uv run poe learn
"""

import html
import json
import re
import sys
from pathlib import Path

from car_agent import ScriptedModel, ToolCall, search
from car_evals import Report, grade, known_part, make_task
from car_sim import HouseWorld, read_houses
from strands.types.content import ContentBlock

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE = REPO_ROOT / "docs" / "learn" / "search-agent.html"
HOUSE_FILE = REPO_ROOT / "packages" / "sim" / "tests" / "data" / "procthor_sample.jsonl"
HOUSE_INDEX = 2
TASK_SEED = 5
SCRIPT = (
    (ToolCall("go_to", {"place": "DiningTable_1"}),),
    (ToolCall("look_around", {}),),
    (ToolCall("go_to", {"place": "CounterTop_1"}),),
    (ToolCall("look_around", {}),),
    (ToolCall("report_found", {"name": "CoffeeMachine_1"}),),
)
SOURCE_BLOCK = re.compile(r'(<pre class="code" data-source="([^"]+)">).*?</pre>', re.DOTALL)


def source_block(match: re.Match[str]) -> str:
    source = (REPO_ROOT / match[2]).read_text(encoding="utf-8").rstrip("\n")
    return f"{match[1]}{html.escape(source, quote=False)}</pre>"


def fill(page: str, start: str, end: str, text: str) -> str:
    if page.count(start) != 1 or page.count(end) != 1:
        msg = f"The page must hold the marks {start} and {end} one time each."
        raise ValueError(msg)
    before, _, rest = page.partition(start)
    return f"{before}{start}{text}{end}{rest.partition(end)[2]}"


def label_and_text(block: ContentBlock, *, is_first: bool) -> tuple[str, str]:
    if "toolUse" in block:
        call = block["toolUse"]
        return "tool call", f"{call['name']}({json.dumps(call['input'])})"
    if "toolResult" in block:
        result = block["toolResult"]
        return f"tool result ({result['status']})", result["content"][0].get("text", "")
    return ("the first message" if is_first else "text from the harness"), block.get("text", "")


def main() -> None:
    house = list(read_houses(HOUSE_FILE))[HOUSE_INDEX]
    task = make_task(house, HOUSE_INDEX, TASK_SEED)
    if task is None:
        msg = f"House {HOUSE_INDEX} has no valid task for the seed {TASK_SEED}."
        raise ValueError(msg)
    model = ScriptedModel(SCRIPT)
    world = HouseWorld(house, task.start)
    result = search(world, known_part(house), task.target_kind, model)
    looked_from = [world.trail[step] for step in world.look_steps]
    verdict = grade(Report(result.found), task.target_kind, house, looked_from)

    messages: list[dict[str, str]] = []
    for number, message in enumerate(result.transcript, start=1):
        label, text = label_and_text(message["content"][0], is_first=number == 1)
        messages.append(
            {
                "role": message["role"],
                "label": f"message {number} · {message['role']} · {label}",
                "text": text,
            }
        )
    found = (
        "nothing"
        if result.found is None
        else (
            f"{result.found.kind} at ({result.found.position.x:.2f}, {result.found.position.y:.2f})"
        )
    )
    trace = {
        "messages": messages,
        "result": [
            ["stop", result.stop.value],
            ["found", found],
            ["model_calls", str(result.model_calls)],
            ["input_tokens", f"{result.input_tokens} (not real: 1,000 for each scripted call)"],
            ["output_tokens", f"{result.output_tokens} (not real: 100 for each scripted call)"],
            ["messages in the transcript", str(len(result.transcript))],
            ["path of the car", f"{world.distance_driven:.1f} m"],
            ["simulated time", f"{world.clock.now():.1f} s"],
            ["verdict of the grader", verdict.value],
        ],
    }
    go_to_spec = next(spec for spec in model.requests[0].tool_specs if spec["name"] == "go_to")

    page = SOURCE_BLOCK.sub(source_block, PAGE.read_text(encoding="utf-8"))
    page = fill(
        page,
        "<!--fill:tool-spec-->",
        "<!--/fill:tool-spec-->",
        html.escape(json.dumps(go_to_spec, indent=2), quote=False),
    )
    page = fill(
        page,
        "/*fill:trace*/",
        "/*/fill:trace*/",
        json.dumps(trace, ensure_ascii=False).replace("</", "<\\/"),
    )
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    sys.stdout.write(f"Filled {PAGE.relative_to(REPO_ROOT).as_posix()}: {verdict.value}.\n")


if __name__ == "__main__":
    main()
