import pytest
from car_agent import DEFAULT_LIMITS, ScriptedModel, SearchResult, Stop, ToolCall, Turn
from car_core import Detection, House, Item, Opening, Point2D, Room
from car_evals import (
    BASELINES,
    MODEL_AGENT,
    Outcome,
    Price,
    SearchTask,
    TaskKind,
    model_entrant,
    price_of,
    run_task,
    summarise,
)

KITCHEN = Room(
    "kitchen",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
LIVING_ROOM = Room(
    "living",
    "LivingRoom",
    (Point2D(4.0, 0.0), Point2D(8.0, 0.0), Point2D(8.0, 4.0), Point2D(4.0, 4.0)),
)
TABLE = Item("DiningTable|1", "DiningTable", Point2D(2.0, 3.5), 0.4, "kitchen")
MUG = Item("Mug|1", "Mug", Point2D(2.1, 3.6), 0.85, "kitchen", holder_id="DiningTable|1")
SOFA = Item("Sofa|1", "Sofa", Point2D(7.0, 3.5), 0.4, "living")
REMOTE = Item(
    "RemoteControl|1", "RemoteControl", Point2D(7.25, 3.5), 0.85, "living", holder_id="Sofa|1"
)
HOUSE = House(
    (KITCHEN, LIVING_ROOM),
    (Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5)),),
    (TABLE, MUG, SOFA, REMOTE),
)
TASK = SearchTask(0, Point2D(0.6, 0.6), "RemoteControl", TaskKind.FIND_ONE, seed=1)
HAIKU = Price(input_usd=0.10, output_usd=0.50, cache_read_usd=0.01)
SONNET = Price(input_usd=2.00, output_usd=10.00, cache_read_usd=0.10)
LOOK = ToolCall("look_around", {})


def drive_look_and_report(place: str, thing: str) -> list[Turn]:
    return [
        [ToolCall("go_to", {"place": place})],
        [LOOK],
        [LOOK],
        [ToolCall("report_found", {"name": thing})],
    ]


def run_the_model(script: list[Turn]) -> tuple[Outcome, SearchResult, float]:
    entrant = model_entrant(ScriptedModel(script), HAIKU, DEFAULT_LIMITS)

    (trial,) = run_task(TASK, HOUSE, (entrant,))

    assert trial.searcher == MODEL_AGENT
    assert trial.model_use is not None
    return trial.outcome, trial.model_use.search, trial.model_use.cost_usd


def test_the_grader_calls_a_report_of_the_target_that_a_look_returned_a_success() -> None:
    outcome, search, cost_usd = run_the_model(drive_look_and_report("Sofa_1", "RemoteControl_1"))

    assert outcome is Outcome.SUCCESS
    assert search.stop is Stop.FOUND
    assert search.found == Detection("RemoteControl", REMOTE.position)
    assert cost_usd == pytest.approx(4 * (1000 * 0.10 + 100 * 0.50) / 1_000_000)


def test_the_grader_calls_a_report_of_another_thing_a_false_find() -> None:
    outcome, search, _ = run_the_model(drive_look_and_report("DiningTable_1", "Mug_1"))

    assert outcome is Outcome.FALSE_FIND
    assert search.found == Detection("Mug", MUG.position)


def test_the_grader_calls_a_report_of_the_sofa_under_the_target_a_false_find() -> None:
    outcome, search, _ = run_the_model(drive_look_and_report("Sofa_1", "Sofa_1"))

    assert outcome is Outcome.FALSE_FIND
    assert search.found == Detection("Sofa", SOFA.position)


def test_the_model_agent_gets_the_known_map_with_no_small_objects() -> None:
    outcome, search, _ = run_the_model([[ToolCall("go_to", {"place": "RemoteControl_1"})], "Stop."])

    assert outcome is Outcome.NOT_FOUND
    first_message = search.transcript[0]["content"][0].get("text", "")
    assert "Sofa_1 (7.00, 3.50)" in first_message
    assert "RemoteControl" not in first_message.removeprefix("Find: RemoteControl")


def test_a_model_error_is_not_found_and_the_next_searcher_still_runs() -> None:
    entrant = model_entrant(ScriptedModel([]), HAIKU, DEFAULT_LIMITS)

    model_trial, *baseline_trials = run_task(TASK, HOUSE, (entrant, *BASELINES))

    assert model_trial.outcome is Outcome.NOT_FOUND
    assert model_trial.model_use is not None
    assert model_trial.model_use.search.stop is Stop.ERROR
    assert [trial.outcome for trial in baseline_trials] == [Outcome.SUCCESS] * 3


def test_the_summary_gives_the_model_use_and_zero_for_the_baselines() -> None:
    entrant = model_entrant(
        ScriptedModel(drive_look_and_report("Sofa_1", "RemoteControl_1")), HAIKU, DEFAULT_LIMITS
    )

    *baselines, model = summarise(run_task(TASK, HOUSE, (*BASELINES, entrant)))

    assert [summary.mean_cost_usd for summary in baselines] == [0.0, 0.0, 0.0]
    assert [summary.mean_model_calls for summary in baselines] == [0.0, 0.0, 0.0]
    assert model.searcher == MODEL_AGENT
    assert (model.mean_model_calls, model.mean_input_tokens, model.mean_output_tokens) == (
        4,
        4000,
        400,
    )
    assert model.mean_cost_usd == pytest.approx(0.0006)
    assert model.success_rate == 1.0


def search_result(input_tokens: int, cache_read: int, cache_write: int) -> SearchResult:
    return SearchResult(
        found=None,
        stop=Stop.GAVE_UP,
        error=None,
        model_calls=1,
        input_tokens=input_tokens,
        output_tokens=100_000,
        cache_read_tokens=cache_read,
        cache_write_tokens=cache_write,
        model_latency_s=1.0,
        transcript=[],
    )


def test_the_cost_counts_each_cached_token_one_time_at_its_own_price() -> None:
    plain = SONNET.cost_usd(search_result(1_000_000, 0, 0))
    cached = SONNET.cost_usd(search_result(1_000_000, 200_000, 100_000))

    assert plain == pytest.approx(2.00 + 1.00)
    assert cached == pytest.approx(
        (700_000 * 2.00 + 200_000 * 0.10 + 100_000 * 1.25 * 2.00) / 1e6 + 1.00
    )


def test_a_price_is_known_for_haiku_and_sonnet_5_5_only() -> None:
    assert price_of("global.anthropic.claude-haiku-5-5") == HAIKU
    assert price_of("us.anthropic.claude-sonnet-5-5-v1:0") == SONNET
    with pytest.raises(ValueError, match="No price is known for the model 'claude-opus-5-5'"):
        price_of("claude-opus-5-5")
