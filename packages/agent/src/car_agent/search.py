"""One turn is one model call and the tools that it asks for. `SearchResult.input_tokens` counts
each input token one time, with the tokens that were read from or written to the prompt cache.
`SearchResult.model_calls` also counts a model call that failed.

`search()` catches each exception from the model call and returns the stop value `error` with
the text of the exception. An error in the first model call is not wrapped by Strands Agents,
and Amazon Bedrock can raise many types there, so the code cannot name a short list.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from car_core import Car, Detection, House, Point2D, Sighting
from strands import Agent
from strands.agent.conversation_manager import NullConversationManager
from strands.hooks import AfterToolsEvent, MessageAddedEvent
from strands.models import BedrockModel, CacheConfig, Model
from strands.tools.executors import SequentialToolExecutor
from strands.types import Limits
from strands.types.content import Message, Messages
from strands.types.event_loop import StopReason, Usage

from car_agent.names import PlaceNames
from car_agent.prompt import SYSTEM_PROMPT, first_message, with_detector
from car_agent.tools import Found, GaveUp, Outcome, SearchTools

MAX_TURNS = 60
MAX_TOTAL_TOKENS = 400_000
DEFAULT_LIMITS: Limits = {"turns": MAX_TURNS, "total_tokens": MAX_TOTAL_TOKENS}
HARNESS_END = "The harness ended the search after an end tool."


class Stop(StrEnum):
    FOUND = "found"
    GAVE_UP = "gave_up"
    NO_REPORT = "no_report"
    TURN_LIMIT = "turn_limit"
    TOKEN_LIMIT = "token_limit"  # noqa: S105
    ERROR = "error"


_LIMIT_STOPS: dict[StopReason, Stop] = {
    "limit_turns": Stop.TURN_LIMIT,
    "limit_total_tokens": Stop.TOKEN_LIMIT,
}


@dataclass(frozen=True, slots=True)
class SearchResult:
    found: Detection | None
    stop: Stop
    error: str | None
    model_calls: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    model_latency_s: float
    transcript: Messages


def bedrock_model(model_id: str) -> Model:
    return BedrockModel(model_id=model_id, cache_config=CacheConfig(strategy="auto"))


def _input_tokens(usage: Usage) -> int:
    cached = usage.get("cacheReadInputTokens", 0) + usage.get("cacheWriteInputTokens", 0)
    input_counts_cache = usage["inputTokens"] + usage["outputTokens"] == usage["totalTokens"]
    return usage["inputTokens"] if input_counts_cache else usage["inputTokens"] + cached


def run_model(  # noqa: PLR0913
    model: Model,
    tools: Sequence[object],
    system_prompt: str,
    prompt: str,
    *,
    ended: Callable[[], bool],
    limits: Limits,
    on_message: Callable[[Message], None] | None,
) -> SearchResult:
    def end_after_an_end_tool(event: AfterToolsEvent) -> None:
        if ended():
            event.end_turn = HARNESS_END

    def pass_on_message(event: MessageAddedEvent) -> None:
        if on_message is not None:
            on_message(event.message)

    agent = Agent(
        model=model,
        tools=list(tools),
        system_prompt=system_prompt,
        hooks=[end_after_an_end_tool, pass_on_message],
        tool_executor=SequentialToolExecutor(),
        conversation_manager=NullConversationManager(),
        callback_handler=None,
    )
    error: str | None = None
    try:
        stop = _LIMIT_STOPS.get(agent(prompt, limits=limits).stop_reason, Stop.NO_REPORT)
    except Exception as model_error:  # noqa: BLE001
        stop, error = Stop.ERROR, str(model_error)
    metrics = agent.event_loop_metrics
    usage = metrics.accumulated_usage
    return SearchResult(
        found=None,
        stop=stop,
        error=error,
        model_calls=metrics.cycle_count,
        input_tokens=_input_tokens(usage),
        output_tokens=usage["outputTokens"],
        cache_read_tokens=usage.get("cacheReadInputTokens", 0),
        cache_write_tokens=usage.get("cacheWriteInputTokens", 0),
        model_latency_s=metrics.accumulated_metrics["latencyMs"] / 1000,
        transcript=agent.messages,
    )


def search(  # noqa: PLR0913
    car: Car,
    house: House,
    target_kind: str,
    model: Model,
    *,
    limits: Limits = DEFAULT_LIMITS,
    on_message: Callable[[Message], None] | None = None,
    memory: Sequence[Sighting] = (),
    detector: bool = False,
) -> SearchResult:
    names = PlaceNames()
    pose = car.pose()
    sightings = [sighting for sighting in memory if sighting.kind == target_kind]
    prompt = first_message(house, target_kind, Point2D(pose.x, pose.y), names, sightings)
    tools = SearchTools(car, house, names)
    result = run_model(
        model,
        [tools.go_to, tools.look_around, tools.report_found, tools.give_up],
        with_detector(SYSTEM_PROMPT) if detector else SYSTEM_PROMPT,
        prompt,
        ended=lambda: tools.outcome is not None,
        limits=limits,
        on_message=on_message,
    )
    return with_outcome(result, tools.outcome)


def with_outcome(result: SearchResult, outcome: Outcome) -> SearchResult:
    match outcome:
        case Found(thing):
            return replace(result, found=thing, stop=Stop.FOUND)
        case GaveUp():
            return replace(result, stop=Stop.GAVE_UP)
        case None:
            return result
