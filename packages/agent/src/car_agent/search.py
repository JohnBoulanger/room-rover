from collections.abc import Callable, Sequence
from dataclasses import dataclass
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
from car_agent.prompt import SYSTEM_PROMPT, first_message
from car_agent.tools import Found, GaveUp, SearchTools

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


def make_agent(
    model: Model,
    tools: Sequence[object],
    system_prompt: str,
    ended: Callable[[], bool],
    on_message: Callable[[Message], None] | None,
) -> Agent:
    def end_after_an_end_tool(event: AfterToolsEvent) -> None:
        if ended():
            event.end_turn = HARNESS_END

    def pass_on_message(event: MessageAddedEvent) -> None:
        if on_message is not None:
            on_message(event.message)

    return Agent(
        model=model,
        tools=list(tools),
        system_prompt=system_prompt,
        hooks=[end_after_an_end_tool, pass_on_message],
        tool_executor=SequentialToolExecutor(),
        conversation_manager=NullConversationManager(),
        callback_handler=None,
    )


def run_agent(agent: Agent, prompt: str, limits: Limits) -> tuple[Stop, str | None]:
    try:
        result = agent(prompt, limits=limits)
    except Exception as model_error:  # noqa: BLE001
        return Stop.ERROR, str(model_error)
    return _LIMIT_STOPS.get(result.stop_reason, Stop.NO_REPORT), None


def search_result(
    agent: Agent, found: Detection | None, stop: Stop, error: str | None
) -> SearchResult:
    metrics = agent.event_loop_metrics
    usage = metrics.accumulated_usage
    return SearchResult(
        found=found,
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
) -> SearchResult:
    names = PlaceNames()
    pose = car.pose()
    sightings = [sighting for sighting in memory if sighting.kind == target_kind]
    prompt = first_message(house, target_kind, Point2D(pose.x, pose.y), names, sightings)
    tools = SearchTools(car, house, names)
    agent = make_agent(
        model,
        [tools.go_to, tools.look_around, tools.report_found, tools.give_up],
        SYSTEM_PROMPT,
        lambda: tools.outcome is not None,
        on_message,
    )
    loop_stop, error = run_agent(agent, prompt, limits)
    match tools.outcome:
        case Found(thing):
            found, stop = thing, Stop.FOUND
        case GaveUp():
            found, stop = None, Stop.GAVE_UP
        case None:
            found, stop = None, loop_stop
    return search_result(agent, found, stop, error)
