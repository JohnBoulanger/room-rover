import pytest
from car_agent import DETECTOR_SIGHT, EXPLORE_PROMPT, RATING_PROMPT, SYSTEM_PROMPT, with_detector


@pytest.mark.parametrize("prompt", [SYSTEM_PROMPT, EXPLORE_PROMPT], ids=["loop", "explore"])
def test_the_detector_prompt_drops_the_sight_rule_and_says_that_a_look_finds_by_chance(
    prompt: str,
) -> None:
    changed = with_detector(prompt)

    assert "1.5 m" in prompt
    assert "1.5 m" not in changed
    assert changed.count(DETECTOR_SIGHT) == 1
    assert "look again from the same place before you report it" in changed
    assert "a look from nearer shows nothing more" not in changed


def test_the_detector_sight_gives_the_chances_and_the_new_chance_from_another_place() -> None:
    assert "one small thing in three within 2 m, one in four at 2 to 3 m" in DETECTOR_SIGHT
    assert "a look from another place gives a new chance" in DETECTOR_SIGHT


def test_the_rating_prompt_has_no_sight_rule_to_change() -> None:
    assert with_detector(RATING_PROMPT) == RATING_PROMPT
