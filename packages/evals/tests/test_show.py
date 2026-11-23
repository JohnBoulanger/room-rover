import pytest
from car_evals.show import message_lines
from strands.types.content import Message

CASES: list[tuple[Message, list[str]]] = [
    (
        {"role": "user", "content": [{"text": "Find: Mug\n\nThe car is in Kitchen_1."}]},
        ["[user] Find: Mug\n\nThe car is in Kitchen_1."],
    ),
    (
        {"role": "assistant", "content": [{"text": "Mugs are often in the kitchen."}]},
        ["[model] Mugs are often in the kitchen."],
    ),
    (
        {
            "role": "assistant",
            "content": [
                {"toolUse": {"toolUseId": "t1", "name": "go_to", "input": {"place": "Bed_1"}}}
            ],
        },
        ['[model calls] go_to(place="Bed_1")'],
    ),
    (
        {
            "role": "user",
            "content": [
                {
                    "toolResult": {
                        "toolUseId": "t1",
                        "status": "success",
                        "content": [{"text": "The car sees 1 thing: Mug_1."}],
                    }
                }
            ],
        },
        ["[tool returns] The car sees 1 thing: Mug_1."],
    ),
    (
        {
            "role": "user",
            "content": [
                {
                    "toolResult": {
                        "toolUseId": "t1",
                        "status": "error",
                        "content": [{"text": "Error: No place has the name 'Garage'."}],
                    }
                }
            ],
        },
        ["[tool returns, error] Error: No place has the name 'Garage'."],
    ),
    (
        {
            "role": "assistant",
            "content": [
                {"text": "I look first."},
                {"toolUse": {"toolUseId": "t2", "name": "look_around", "input": {}}},
                {"cachePoint": {"type": "default"}},
            ],
        },
        ["[model] I look first.", "[model calls] look_around()"],
    ),
]


@pytest.mark.parametrize(
    ("message", "lines"),
    CASES,
    ids=["user text", "model text", "tool call", "tool result", "tool error", "two blocks"],
)
def test_each_block_of_a_message_becomes_one_labelled_entry(
    message: Message, lines: list[str]
) -> None:
    assert message_lines(message) == lines
