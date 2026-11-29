import copy
import json
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from typing import Any

from strands.models import Model
from strands.types.content import Messages
from strands.types.event_loop import Usage
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolSpec

USAGE_PER_CALL: Usage = {"inputTokens": 1000, "outputTokens": 100, "totalTokens": 1100}


@dataclass(frozen=True, slots=True)
class ToolCall:
    name: str
    input: dict[str, Any]


type Turn = str | Sequence[ToolCall | str]


@dataclass(frozen=True, slots=True)
class ModelRequest:
    messages: Messages
    tool_specs: list[ToolSpec]
    system_prompt: str | None


def _text_events(text: str) -> list[StreamEvent]:
    return [
        {"contentBlockStart": {"start": {}}},
        {"contentBlockDelta": {"delta": {"text": text}}},
        {"contentBlockStop": {}},
    ]


def _turn_events(turn: Turn, call_number: int) -> list[StreamEvent]:
    if isinstance(turn, str):
        return [*_text_events(turn), {"messageStop": {"stopReason": "end_turn"}}]
    events: list[StreamEvent] = []
    for index, call in enumerate(turn):
        if isinstance(call, str):
            events.extend(_text_events(call))
            continue
        tool_use_id = f"call{call_number}_tool{index}"
        events.append(
            {
                "contentBlockStart": {
                    "start": {"toolUse": {"name": call.name, "toolUseId": tool_use_id}}
                }
            }
        )
        events.append(
            {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(call.input)}}}}
        )
        events.append({"contentBlockStop": {}})
    uses_a_tool = any(isinstance(call, ToolCall) for call in turn)
    events.append({"messageStop": {"stopReason": "tool_use" if uses_a_tool else "end_turn"}})
    return events


class ScriptedModel(Model):
    def __init__(self, turns: Sequence[Turn], usage: Usage = USAGE_PER_CALL) -> None:
        self._turns = list(turns)
        self._usage = usage
        self.requests: list[ModelRequest] = []

    def update_config(self, **model_config: object) -> None:
        pass

    def get_config(self) -> dict[str, Any]:
        return {}

    async def structured_output(
        self, *_args: object, **_kwargs: object
    ) -> AsyncGenerator[Any, None]:
        msg = "The scripted model has no structured output."
        raise NotImplementedError(msg)
        yield

    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        **_kwargs: object,
    ) -> AsyncGenerator[StreamEvent, None]:
        self.requests.append(ModelRequest(copy.deepcopy(messages), tool_specs or [], system_prompt))
        if not self._turns:
            msg = f"The script has no turn left for model call {len(self.requests)}."
            raise RuntimeError(msg)
        yield {"messageStart": {"role": "assistant"}}
        for event in _turn_events(self._turns.pop(0), len(self.requests)):
            yield event
        yield {"metadata": {"usage": self._usage, "metrics": {"latencyMs": 1}}}
