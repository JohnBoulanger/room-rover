"""A simple program in the place of the model, for the race demo before the real searches are
recorded (decision 0047). It calls no model and costs nothing. It reads the same text as the model
and uses the same tools, so its searches also test the whole way from the agent to the page.

It looks, checks one piece of furniture of the room where the car is, and drives to the nearest
frontier that is at least 1.6 m wide. When no such frontier is open, it checks the furniture that
is left. Of the settings tried in the demo home on 2026-12-28 (1 or 2 checks in a room, frontiers
from 0, 1.0, or 1.6 m), these drive the least: 114 m on average, compared with 127 to 162 m.
"""

import math
import re
from collections.abc import AsyncGenerator

from car_agent import ScriptedModel, ToolCall, Turn
from strands.types.content import Messages
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolSpec

from car_evals.demo_run import text_of
from car_evals.dog import DOG_KIND

STAND_IN_ID = "stand-in"
CHECKS_IN_A_ROOM = 1
MIN_FRONTIER_M = 1.6
HIDING_KINDS = {
    "Sofa": "the sofa",
    "Bed": "the bed",
    "Desk": "the desk",
    "Bathtub": "the bath tub",
    "Piano": "the piano",
    "DrumKit": "the drums",
    "DiningTable": "the table",
    "ShelvingUnit": "the shelf",
    "Fridge": "the fridge",
    "TVStand": "the TV",
}
HELLO = "I am a simple program that stands in for Claude."
LOOK = ToolCall("look_around", {})
CAR_IS_AT = re.compile(r"The car is at \((-?[\d.]+), (-?[\d.]+)\) in (Area_\d+)")
FRONTIER = re.compile(r"(Frontier_\d+) \((-?[\d.]+), (-?[\d.]+)\)[^\n]*?, ([\d.]+) m wide")
THING = re.compile(r"(([A-Za-z]+)_\d+) in (Area_\d+)")


class StandInModel(ScriptedModel):
    def __init__(self) -> None:
        super().__init__([])
        self._begin()

    def _begin(self) -> None:
        self._here = (0.0, 0.0)
        self._area = ""
        self._frontiers: dict[str, tuple[float, float]] = {}
        self._to_check: dict[str, str] = {}
        self._checks: dict[str, int] = {}
        self._known: set[str] = set()
        self._saw_the_dog = False

    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        **kwargs: object,
    ) -> AsyncGenerator[StreamEvent, None]:
        text = text_of(messages[-1])
        if len(messages) == 1:
            self._begin()
            self._read(text)
            self._turns.append([HELLO, LOOK])
        else:
            self._read(text)
            self._turns.append(self._next_turn(text))
        async for event in super().stream(messages, tool_specs, system_prompt, **kwargs):
            yield event

    def _read(self, text: str) -> None:
        for x, y, area in CAR_IS_AT.findall(text):
            self._here, self._area = (float(x), float(y)), area
        frontiers = FRONTIER.findall(text)
        if frontiers or "No frontier is open" in text:
            self._frontiers = {
                name: (float(x), float(y))
                for name, x, y, width in frontiers
                if float(width) >= MIN_FRONTIER_M
            }
        for name, kind, area in THING.findall(text):
            if kind in HIDING_KINDS and name not in self._known:
                self._known.add(name)
                self._to_check[name] = area

    def _next_turn(self, text: str) -> Turn:
        dog = next((name for name, kind, _ in THING.findall(text) if kind == DOG_KIND), None)
        if dog is not None and self._saw_the_dog:
            return ["There he is.", ToolCall("report_found", {"name": dog})]
        if dog is not None:
            self._saw_the_dog = True
            return ["I see the dog. I look again to be sure.", LOOK]
        in_this_room = [name for name, area in self._to_check.items() if area == self._area]
        checks = self._checks.get(self._area, 0)
        if in_this_room and checks < CHECKS_IN_A_ROOM:
            self._checks[self._area] = checks + 1
            return self._check(in_this_room[0])
        if self._frontiers:
            nearest = min(
                self._frontiers, key=lambda name: math.dist(self._here, self._frontiers[name])
            )
            place = ToolCall("go_to", {"place": nearest})
            return ["I drive to the nearest open edge of the map.", place, LOOK]
        if self._to_check:
            return self._check(next(iter(self._to_check)))
        return ["I checked each room.", ToolCall("give_up", {"reason": "no place is left"})]

    def _check(self, name: str) -> Turn:
        del self._to_check[name]
        words = HIDING_KINDS[name.rpartition("_")[0]]
        return [f"I check around {words}.", ToolCall("go_to", {"place": name}), LOOK]
