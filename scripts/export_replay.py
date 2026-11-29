import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from itertools import islice
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from car_agent import ROOM_KINDS, PlaceNames
from car_agent.prompt import first_message, room_names
from car_core import House, Point2D
from car_evals import MODEL_AGENT, NO_NOTES, known_part
from car_evals.show import message_lines
from car_sim import DEFAULT_SIGHT_RANGE, SCAN_RANGE_M, NavGrid, SeenMap, read_houses

if TYPE_CHECKING:
    from strands.types.content import Message

REPLAY_FORMAT = 1
ROW_REPLAY_FORMAT = 2
DECIMALS = 3
CAR_AT = re.compile(r"The car is at \((?P<x>-?[0-9]+\.[0-9]+), (?P<y>-?[0-9]+\.[0-9]+)\)")
TEXT_TOLERANCE_M = 0.0051
END_TOOLS = frozenset({"report_found", "give_up"})

type Record = dict[str, Any]


class Action(StrEnum):
    START = "start"
    DRIVE = "drive"
    LOOK = "look"
    END = "end"


@dataclass(slots=True)
class Step:
    action: Action
    trail_index: int
    place: str | None = None
    messages: list[int] = field(default_factory=list[int])


class ReplayError(ValueError):
    pass


def xy(point: Point2D) -> list[float]:
    return [round(point.x, DECIMALS), round(point.y, DECIMALS)]


def house_geometry(index: int, house: House) -> Record:
    known = known_part(house)
    names = PlaceNames()
    first_message(known, "", Point2D(0.0, 0.0), names)
    rooms = room_names(house)
    return {
        "house_index": index,
        "rooms": [
            {
                "name": rooms[room.id],
                "kind": room.kind,
                "outline": [xy(corner) for corner in room.outline],
                "label_at": xy(room.inside_point()),
            }
            for room in house.rooms
        ],
        "openings": [
            {"start": xy(opening.start), "end": xy(opening.end)} for opening in house.openings
        ],
        "furniture": [
            {
                "name": names.name(item.kind, item.position),
                "kind": item.kind,
                "position": xy(item.position),
            }
            for item in known.items
        ],
    }


def look_steps(record: Record) -> list[Step]:
    steps = [Step(Action.START, 0)]
    cursor = 0
    for look in record["look_steps"]:
        if look > cursor:
            steps.append(Step(Action.DRIVE, look))
            cursor = look
        steps.append(Step(Action.LOOK, look))
    last = len(record["trail"]) - 1
    if last > cursor:
        steps.append(Step(Action.DRIVE, last))
    steps.append(Step(Action.END, last))
    return steps


def tool_results(transcript: Sequence[Record]) -> dict[str, Record]:
    return {
        block["toolResult"]["toolUseId"]: block["toolResult"]
        for message in transcript
        for block in message["content"]
        if "toolResult" in block
    }


def drive_end(trail: Sequence[Sequence[float]], cursor: int, result: Record) -> int:
    text = " ".join(part.get("text", "") for part in result["content"])
    match = CAR_AT.search(text)
    if match is None:
        msg = f"a go_to result does not say where the car is: {text!r}"
        raise ReplayError(msg)
    x, y = float(match["x"]), float(match["y"])
    for index in range(cursor, len(trail)):
        if abs(trail[index][0] - x) <= TEXT_TOLERANCE_M and abs(trail[index][1] - y) <= (
            TEXT_TOLERANCE_M
        ):
            return index
    msg = f"the trail has no point at ({x}, {y}) after point {cursor}"
    raise ReplayError(msg)


def tool_step(use: Record, result: Record, trail: Sequence[Sequence[float]], cursor: int) -> Step:
    if use["name"] == "go_to":
        return Step(Action.DRIVE, drive_end(trail, cursor, result), str(use["input"]["place"]))
    if use["name"] == "look_around":
        return Step(Action.LOOK, cursor)
    return Step(Action.END, cursor)


def model_steps(record: Record) -> list[Step]:
    transcript: list[Record] = record["model_use"]["transcript"]
    trail: list[list[float]] = record["trail"]
    results = tool_results(transcript)
    steps = [Step(Action.START, 0)]
    current = steps[:]
    cursor = 0
    for number, message in enumerate(transcript):
        new: list[Step] = []
        uses = [block["toolUse"] for block in message["content"] if "toolUse" in block]
        for use in uses:
            result = results.get(use["toolUseId"])
            acts = use["name"] in {"go_to", "look_around", *END_TOOLS}
            if result is not None and result["status"] == "success" and acts:
                new.append(tool_step(use, result, trail, cursor))
                cursor = new[-1].trail_index
        if new:
            steps.extend(new)
            current = new
        for step in current:
            step.messages.append(number)
    if steps[-1].action is not Action.END:
        steps.append(Step(Action.END, cursor))
    looks = [step.trail_index for step in steps if step.action is Action.LOOK]
    if looks != record["look_steps"] or cursor != len(trail) - 1:
        msg = "the tool calls of the transcript do not give the trail and the looks of the trial"
        raise ReplayError(msg)
    return steps


def steps_of(record: Record) -> list[Step]:
    if record["searcher"] == MODEL_AGENT:
        return model_steps(record)
    steps = look_steps(record)
    if record["model_use"] is not None:
        steps[0].messages = list(range(len(record["model_use"]["transcript"])))
    return steps


def shown_messages(transcript: Sequence[Record]) -> list[Record]:
    shown: list[Record] = []
    for message in transcript:
        parts = [line[1:].partition("] ") for line in message_lines(cast("Message", message))]
        shown.append(
            {"role": message["role"], "lines": [{"label": a, "text": b} for a, _, b in parts]}
        )
    return shown


def replay_trial(record: Record, house: House) -> Record:
    missing_before_memory: Record = {"faults_met": {}, "sightings": []}
    trial = missing_before_memory | {
        key: value for key, value in record.items() if key != "model_use"
    }
    use = record["model_use"]
    if use is not None:
        trial["model_use"] = {key: value for key, value in use.items() if key != "transcript"}
        trial["messages"] = shown_messages(use["transcript"])
    else:
        trial["model_use"] = None
        trial["messages"] = []
    moved = {
        move["id"]: [round(value, DECIMALS) for value in move["position"]]
        for move in record.get("moves", [])
    }
    trial["targets"] = [
        moved.get(item.id, xy(item.position))
        for item in house.items
        if item.kind == record["target_kind"]
    ]
    trial["steps"] = [asdict(step) for step in steps_of(record)]
    return trial


def find_parts(record: Record) -> list[Record]:
    finds: list[Record] = record["finds"]
    last = len(record["trail"]) - 1
    parts: list[Record] = []
    looked = 0
    for number, find in enumerate(finds):
        start = find["first_step"]
        end = finds[number + 1]["first_step"] if number + 1 < len(finds) else last
        looks = record["look_steps"][looked : looked + find["looks"]]
        looked += find["looks"]
        parts.append(
            {
                "trail": record["trail"][start : end + 1],
                "look_steps": [step - start for step in looks],
                "model_use": find["model_use"],
            }
        )
    return parts


def area_labels(transcript: Sequence[Record]) -> list[tuple[int, str, str]]:
    results = tool_results(transcript)
    kinds = {kind.casefold(): kind for kind in ROOM_KINDS}
    labels: list[tuple[int, str, str]] = []
    for number, message in enumerate(transcript):
        for block in message["content"]:
            use = block.get("toolUse")
            if use is None or use["name"] != "name_area":
                continue
            result = results.get(use["toolUseId"])
            if result is not None and result["status"] == "success":
                area = str(use["input"]["area"]).strip().casefold()
                kind = kinds[str(use["input"]["room_kind"]).strip().casefold()]
                labels.append((number, area, kind))
    return labels


def row_steps(record: Record, house: House) -> list[Record]:
    grid = NavGrid(house)
    seen = SeenMap(house, grid)
    scans = [(int(step), [(cell[0], cell[1]) for cell in cells]) for step, cells in record["scans"]]
    labels: dict[str, str] = {}
    steps: list[Record] = []
    for number, (find, part) in enumerate(zip(record["finds"], find_parts(record), strict=True)):
        if record["searcher"] == NO_NOTES:
            labels = {}
        start = find["first_step"]
        use = part["model_use"]
        transcript: list[Record] = [] if use is None else use["transcript"]
        named = area_labels(transcript)
        part_steps = model_steps(part) if use is not None else look_steps(part)
        if use is not None and part_steps[0].messages == []:
            part_steps[0].messages = [0]
        upto = -1
        for step in part_steps:
            index = step.trail_index + start
            while scans and scans[0][0] <= index:
                seen.add(scans.pop(0)[1])
            upto = max([upto, *step.messages])
            labels.update({area: kind for at, area, kind in named if at <= upto})
            known = seen.known_map()
            steps.append(
                {
                    "action": step.action.value,
                    "trail_index": index,
                    "place": step.place,
                    "find": number,
                    "messages": step.messages,
                    "frontiers": [
                        [*xy(frontier.position), round(frontier.width_m, DECIMALS)]
                        for frontier in known.frontiers
                    ],
                    "areas": [
                        {"id": area.id, "point": xy(area.point), "kind": labels.get(area.id)}
                        for area in known.areas
                    ],
                }
            )
    return steps


def row_trial(record: Record, house: House) -> Record:
    trial = {key: value for key, value in record.items() if key != "finds"}
    finds: list[Record] = []
    for find in record["finds"]:
        shown = {key: value for key, value in find.items() if key != "model_use"}
        use = find["model_use"]
        shown["model_use"] = (
            None
            if use is None
            else {key: value for key, value in use.items() if key != "transcript"}
        )
        shown["messages"] = [] if use is None else shown_messages(use["transcript"])
        shown["targets"] = [
            xy(item.position) for item in house.items if item.kind == find["target_kind"]
        ]
        finds.append(shown)
    trial["finds"] = finds
    trial["steps"] = row_steps(record, house)
    return trial


def row_house_geometry(index: int, house: House) -> Record:
    geometry = house_geometry(index, house)
    for piece in geometry["furniture"]:
        piece["name"] = piece["kind"]
    return geometry


def replay_rows(results: Record, houses: Sequence[House]) -> Record:
    used = sorted({int(record["house_index"]) for record in results["rows"]})
    return {
        "replay_format": ROW_REPLAY_FORMAT,
        "mode": "unknown_home",
        "sight_range_m": DEFAULT_SIGHT_RANGE,
        "scan_range_m": SCAN_RANGE_M,
        "cell_size_m": NavGrid(houses[used[0]]).cell_size,
        "row": results["row"],
        "no_notes": results["no_notes"],
        "summaries": results["summaries"],
        "houses": [row_house_geometry(index, houses[index]) for index in used],
        "trials": [
            row_trial(record, houses[int(record["house_index"])]) for record in results["rows"]
        ],
    }


def replay(results: Record, houses: Sequence[House]) -> Record:
    used = sorted({int(record["house_index"]) for record in results["trials"]})
    return {
        "replay_format": REPLAY_FORMAT,
        "sight_range_m": DEFAULT_SIGHT_RANGE,
        "condition": results["condition"],
        "faults": results.get("faults", False),
        "find_again": results.get("find_again", False),
        "memory": results.get("memory", False),
        "summaries": results["summaries"],
        "houses": [house_geometry(index, houses[index]) for index in used],
        "trials": [
            replay_trial(record, houses[int(record["house_index"])]) for record in results["trials"]
        ],
    }


def main(arguments: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Write a replay file for viewer/replay.html: the trials of an --out file with the "
            "rooms, the openings, and the furniture of each house that they use."
        )
    )
    parser.add_argument("house_file", type=Path, help="the house file of the run")
    parser.add_argument("results", type=Path, help="the --out file of the run")
    parser.add_argument("replay", type=Path, help="the replay file to write")
    options = parser.parse_args(arguments)
    results = cast("Record", json.loads(options.results.read_text(encoding="utf-8")))
    records = results["rows"] if "rows" in results else results["trials"]
    if not records:
        parser.error(f"{options.results} has no trial")
    last = max(record["house_index"] for record in records)
    houses = list(islice(read_houses(options.house_file), last + 1))
    if len(houses) <= last:
        parser.error(
            f"{options.house_file} has {len(houses)} houses, and a trial uses house {last}"
        )
    try:
        written = replay_rows(results, houses) if "rows" in results else replay(results, houses)
    except ReplayError as error:
        parser.error(f"{options.results}: {error}")
    options.replay.write_text(json.dumps(written), encoding="utf-8")
    sys.stdout.write(
        f"Wrote {len(written['trials'])} trials in {len(written['houses'])} houses "
        f"to {options.replay}.\n"
    )


if __name__ == "__main__":
    main()
