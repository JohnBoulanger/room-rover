"""A model trial of the loop design has no record of where each drive ended. The script finds it
from the text of each `go_to` result, "The car is at (x, y)". That text rounds to 0.01 m, so the
script takes the first trail point from the current one on that is within 0.0051 m in x and in
y. The script stops with an error when the tool calls do not give the trail and the looks of the
trial.

A replay of a row run has the format 3 (decision 0039). It holds the trail, the new cells of
each scan with the area of each cell, the wall pieces, the finds, and the steps. Each step holds
the find that it belongs to, its messages, the open frontiers and the areas of the map at that
step, and `seen`, the things that the look of that step returned. `seen` is empty for a step
that is not a look. Each message of a find belongs to one step: the message with the tool calls
belongs to the first step that the calls make, and each later message belongs to the last step
so far, so a message with the results of a drive and a look belongs to the look.
`finds[k].labels` gives each successful `name_area` call with the number of the message that
holds it. `keeps_notes` is false for the searcher "model agent, no notes", whose agent starts
each find with empty notes. The last message of a find that the harness ended has the role
`harness`. A drive to a named place also holds `goal`, the position that the messages gave for
that name, found by the name with spaces removed and with no difference between capital and
small letters, as `go_to` reads it. That text rounds to 0.01 m, so the app takes a frontier as
the goal when it is within 0.0051 m in x and in y. The file also holds the full trail and all
finds, so the app must not show a part before its time. The only true positions in the file are
`finds[k].targets`. The exporter rebuilds the map from the scans of the trial.

A wall piece is a part of the outline of a room. The pieces of one straight line are joined, the
openings on that line are cut out, and the rest is cut at each multiple of the cell size (0.25
m) along the line and at each end of a side of a room. So a piece is at most one cell long, two
rooms that share a wall share its pieces, no piece lies across an opening, and each piece lies
wholly on the sides of the rooms that hold it. A piece shows from the first scan that sees a
cell of a room that holds the piece, with the centre of the cell at most one cell size from the
piece. A cell of a room on the other side of a wall, such as at a T-junction, does not show the
piece. A piece that no such seen cell is near is not in the file.
"""

import argparse
import json
import math
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from itertools import islice, pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from car_agent import ROOM_KINDS, PlaceNames
from car_agent.names import name_key
from car_agent.prompt import first_message, room_names
from car_agent.search import HARNESS_END
from car_core import FURNITURE_KINDS, House, Item, Point2D
from car_evals import MODEL_AGENT, NO_NOTES, known_part
from car_evals.show import message_lines
from car_sim import (
    DEFAULT_SIGHT_RANGE,
    SCAN_RANGE_M,
    Cell,
    MapScan,
    NavGrid,
    SeenMap,
    grid_of,
    items_in_a_look,
    read_houses,
)

if TYPE_CHECKING:
    from strands.types.content import Message

REPLAY_FORMAT = 1
ROW_REPLAY_FORMAT = 3
DECIMALS = 3
POINT_TEXT = r"\((?P<x>-?[0-9]+\.[0-9]+), (?P<y>-?[0-9]+\.[0-9]+)\)"
CAR_AT = re.compile(rf"The car is at {POINT_TEXT}")
NAMED_POINT = re.compile(rf"(?<!\w)(?P<name>\w+) {POINT_TEXT}")
LINE_DECIMALS = 6
LINE_TOLERANCE = 1e-6
SCAN_FIELDS = 3
ROW_TRIAL_KEYS = ("house_index", "start", "seed", "searcher", "repeat", "trail")
TEXT_TOLERANCE_M = 0.0051
END_TOOLS = frozenset({"report_found", "give_up"})
HARNESS_NOTE = {"role": "harness", "lines": [{"label": "harness", "text": HARNESS_END}]}

type Record = dict[str, Any]
type Line = tuple[float, float, float]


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


def model_steps(record: Record, *, each_message_once: bool = False) -> list[Step]:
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
        if each_message_once:
            (new or current)[0 if new else -1].messages.append(number)
        else:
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


def wall_line(start: Point2D, end: Point2D) -> tuple[Line, float, float]:
    length = start.distance_to(end)
    ux, uy = (end.x - start.x) / length, (end.y - start.y) / length
    if ux < -LINE_TOLERANCE or (abs(ux) <= LINE_TOLERANCE and uy < 0):
        ux, uy = -ux, -uy
    ux, uy = round(ux, LINE_DECIMALS), round(uy, LINE_DECIMALS)
    offset = round(ux * start.y - uy * start.x, LINE_DECIMALS)
    first, second = sorted((ux * start.x + uy * start.y, ux * end.x + uy * end.y))
    return (ux, uy, offset), first, second


def point_on(line: Line, along: float) -> Point2D:
    ux, uy, offset = line
    return Point2D(ux * along - uy * offset, uy * along + ux * offset)


def merged(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    joined: list[tuple[float, float]] = []
    for low, high in sorted(spans):
        if joined and low <= joined[-1][1] + LINE_TOLERANCE:
            joined[-1] = (joined[-1][0], max(joined[-1][1], high))
        else:
            joined.append((low, high))
    return joined


def solid_parts(
    span: tuple[float, float], holes: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    low, high = span
    parts: list[tuple[float, float]] = []
    for hole_low, hole_high in holes:
        if hole_high <= low or hole_low >= high:
            continue
        if hole_low > low:
            parts.append((low, hole_low))
        low = max(low, hole_high)
    if high - low > LINE_TOLERANCE:
        parts.append((low, high))
    return parts


def cut_points(low: float, high: float, size: float, ends: Sequence[float]) -> list[float]:
    multiples = (
        number * size for number in range(math.floor(low / size), math.ceil(high / size) + 1)
    )
    inside = sorted(
        value
        for value in (*multiples, *ends)
        if low + LINE_TOLERANCE < value < high - LINE_TOLERANCE
    )
    cuts = [low]
    for value in [*inside, high]:
        if value > cuts[-1] + LINE_TOLERANCE:
            cuts.append(value)
    return cuts


def wall_pieces(house: House, cell_size: float) -> list[tuple[Point2D, Point2D, frozenset[str]]]:
    walls: dict[Line, list[tuple[float, float, str]]] = {}
    holes: dict[Line, list[tuple[float, float]]] = {}
    for room in house.rooms:
        for start, end in zip(room.outline, (*room.outline[1:], room.outline[0]), strict=True):
            if start.distance_to(end) > LINE_TOLERANCE:
                line, low, high = wall_line(start, end)
                walls.setdefault(line, []).append((low, high, room.id))
    for opening in house.openings:
        line, low, high = wall_line(opening.start, opening.end)
        holes.setdefault(line, []).append((low, high))
    pieces: list[tuple[Point2D, Point2D, frozenset[str]]] = []
    for line, sides in walls.items():
        ends = [end for low, high, _ in sides for end in (low, high)]
        for span in merged([(low, high) for low, high, _ in sides]):
            for low, high in solid_parts(span, merged(holes.get(line, []))):
                for a, b in pairwise(cut_points(low, high, cell_size, ends)):
                    owners = frozenset(
                        room
                        for side_low, side_high, room in sides
                        if side_low - LINE_TOLERANCE <= a and b <= side_high + LINE_TOLERANCE
                    )
                    pieces.append((point_on(line, a), point_on(line, b), owners))
    return pieces


def distance_to_piece(point: Point2D, start: Point2D, end: Point2D) -> float:
    dx, dy = end.x - start.x, end.y - start.y
    along = ((point.x - start.x) * dx + (point.y - start.y) * dy) / (dx * dx + dy * dy)
    nearest = min(1.0, max(0.0, along))
    return point.distance_to(Point2D(start.x + nearest * dx, start.y + nearest * dy))


def cells_next_to(grid: NavGrid, start: Point2D, end: Point2D) -> list[Cell]:
    size = grid.cell_size
    columns = range(
        math.floor(min(start.x, end.x) / size) - 1, math.floor(max(start.x, end.x) / size) + 2
    )
    rows = range(
        math.floor(min(start.y, end.y) / size) - 1, math.floor(max(start.y, end.y) / size) + 2
    )
    return [
        (column, row)
        for column in columns
        for row in rows
        if distance_to_piece(grid.centre((column, row)), start, end) <= size + LINE_TOLERANCE
    ]


def map_scans(record: Record) -> list[MapScan]:
    def cell_of(cell: Sequence[int]) -> Cell:
        return (int(cell[0]), int(cell[1]))

    if any(len(entry) != SCAN_FIELDS for entry in record["scans"]):
        msg = (
            "a scan of this row has no walls, so the file is older than decision 0040; "
            "run the eval again"
        )
        raise ReplayError(msg)
    return [
        MapScan(
            int(index),
            tuple(cell_of(cell) for cell in cells),
            tuple((cell_of(wall[0]), cell_of(wall[1])) for wall in walls),
        )
        for index, cells, walls in record["scans"]
    ]


def row_scans(record: Record, grid: NavGrid) -> list[Record]:
    seen = SeenMap(grid)
    scans: list[Record] = []
    for scan in map_scans(record):
        seen.add(scan.cells, scan.walls)
        if scan.cells:
            scans.append(
                {
                    "trail_index": scan.trail_index,
                    "cells": [[*cell, seen.cells[cell]] for cell in scan.cells],
                }
            )
    return scans


def row_walls(house: House, grid: NavGrid, scans: Sequence[Record]) -> list[list[float]]:
    first_scan: dict[Cell, int] = {}
    for number, scanned in enumerate(scans):
        for column, row, _ in scanned["cells"]:
            first_scan.setdefault((column, row), number)
    walls: list[list[float]] = []
    for start, end, owners in wall_pieces(house, grid.cell_size):
        near = [
            first_scan[cell]
            for cell in cells_next_to(grid, start, end)
            if cell in first_scan and grid.room_of(cell) in owners
        ]
        if near:
            walls.append([*xy(start), *xy(end), min(near)])
    return sorted(walls, key=lambda wall: wall[4])


def message_texts(message: Record) -> Iterator[str]:
    for block in message["content"]:
        if "text" in block:
            yield block["text"]
        if "toolResult" in block:
            yield from (part["text"] for part in block["toolResult"]["content"] if "text" in part)


def place_position(transcript: Sequence[Record], upto: int, place: str) -> list[float] | None:
    found = [
        match
        for message in transcript[: upto + 1]
        for text in message_texts(message)
        for match in NAMED_POINT.finditer(text)
        if name_key(match["name"]) == name_key(place)
    ]
    return None if not found else [float(found[-1]["x"]), float(found[-1]["y"])]


def seen_in_look(house: House, eye: Sequence[float]) -> list[Record]:
    return [
        {
            "kind": item.kind,
            "position": xy(item.position),
            "furniture": item.kind in FURNITURE_KINDS,
        }
        for item in items_in_a_look(
            house, Point2D(eye[0], eye[1]), DEFAULT_SIGHT_RANGE, SCAN_RANGE_M
        )
    ]


def row_steps(record: Record, house: House) -> list[Record]:
    grid = grid_of(house)
    seen = SeenMap(grid)
    scans = map_scans(record)
    steps: list[Record] = []
    for number, (find, part) in enumerate(zip(record["finds"], find_parts(record), strict=True)):
        start = find["first_step"]
        use = part["model_use"]
        transcript: list[Record] = [] if use is None else use["transcript"]
        part_steps = look_steps(part) if use is None else model_steps(part, each_message_once=True)
        upto = -1
        for step in part_steps:
            index = step.trail_index + start
            while scans and scans[0].trail_index <= index:
                scan = scans.pop(0)
                seen.add(scan.cells, scan.walls)
            upto = max([upto, *step.messages])
            known = seen.known_map()
            steps.append(
                {
                    "action": step.action.value,
                    "trail_index": index,
                    "place": step.place,
                    "goal": None
                    if step.place is None
                    else place_position(transcript, upto, step.place),
                    "find": number,
                    "messages": step.messages,
                    "frontiers": [
                        [*xy(frontier.position), round(frontier.width_m, DECIMALS)]
                        for frontier in known.frontiers
                    ],
                    "areas": [{"id": area.id, "point": xy(area.point)} for area in known.areas],
                    "seen": seen_in_look(house, record["trail"][index])
                    if step.action is Action.LOOK
                    else [],
                }
            )
    return steps


def row_messages(transcript: Sequence[Record]) -> list[Record]:
    return [
        HARNESS_NOTE
        if message["role"] == "assistant"
        and [block.get("text") for block in message["content"]] == [HARNESS_END]
        else shown
        for message, shown in zip(transcript, shown_messages(transcript), strict=True)
    ]


def row_find(find: Record, house: House) -> Record:
    shown = {key: value for key, value in find.items() if key != "model_use"}
    use = find["model_use"]
    transcript: list[Record] = [] if use is None else use["transcript"]
    shown["model_use"] = (
        None if use is None else {key: value for key, value in use.items() if key != "transcript"}
    )
    shown["messages"] = row_messages(transcript)
    shown["labels"] = [
        {"area": area, "kind": kind, "message": number}
        for number, area, kind in area_labels(transcript)
    ]
    shown["targets"] = [
        xy(item.position) for item in house.items if item.kind == find["target_kind"]
    ]
    return shown


def row_trial(record: Record, house: House) -> Record:
    grid = grid_of(house)
    scans = row_scans(record, grid)
    return {
        **{key: record[key] for key in ROW_TRIAL_KEYS},
        "keeps_notes": record["searcher"] != NO_NOTES,
        "scans": scans,
        "walls": row_walls(house, grid, scans),
        "finds": [row_find(find, house) for find in record["finds"]],
        "steps": row_steps(record, house),
    }


def with_added(record: Record, house: House) -> House:
    added = tuple(
        Item(
            id=str(raw["id"]),
            kind=str(raw["kind"]),
            position=Point2D(float(raw["position"][0]), float(raw["position"][1])),
            height=float(raw["height"]),
            room_id=str(raw["room_id"]),
            holder_id=None if raw["holder_id"] is None else str(raw["holder_id"]),
        )
        for raw in record.get("added", [])
    )
    return House(house.rooms, house.openings, (*house.items, *added))


def replay_rows(results: Record, houses: Sequence[House]) -> Record:
    first = int(results["rows"][0]["house_index"])
    return {
        "replay_format": ROW_REPLAY_FORMAT,
        "mode": "unknown_home",
        "cell_size_m": NavGrid(houses[first]).cell_size,
        "sight_range_m": DEFAULT_SIGHT_RANGE,
        "scan_range_m": SCAN_RANGE_M,
        "row": results["row"],
        "no_notes": results["no_notes"],
        "summaries": results["summaries"],
        "trials": [
            row_trial(record, with_added(record, houses[int(record["house_index"])]))
            for record in results["rows"]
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
            "Write a replay file. The trials of a given-map run get the rooms, the openings, and "
            "the furniture of each house, for viewer/replay.html. The rows of an unknown-home "
            "run get only what the car saw, for viewer/home-replay."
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
    houses_used = len({trial["house_index"] for trial in written["trials"]})
    sys.stdout.write(
        f"Wrote {len(written['trials'])} trials in {houses_used} houses to {options.replay}.\n"
    )


if __name__ == "__main__":
    main()
