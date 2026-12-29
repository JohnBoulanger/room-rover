import json
from pathlib import Path

import pytest
from car_agent import HomeNotes, ScriptedModel, ToolCall, Turn, explore
from car_core import Point2D
from car_evals import price_of
from car_evals.cost import Price
from car_evals.demo_home import (
    DemoHome,
    DemoWorld,
    HidingPlace,
    mirrored,
    read_demo_home,
    with_dog,
)
from car_evals.demo_run import AT_THE_DOG_M, DemoRun, record_search
from car_evals.demo_stand_in import STAND_IN_ID, StandInModel
from car_evals.dog import DOG_KIND
from car_sim import MappingWorld, grid_of, has_clear_line

DEMO_SOURCE = Path(__file__).resolve().parents[3] / "demo" / "src"
HOME_FILE = DEMO_SOURCE / "home.json"
RUN_FILES = sorted((DEMO_SOURCE / "runs").glob("*.json"))
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
FREE = Price(0.0, 0.0, 0.0)
VISITOR_LINE = "People who do not know this car watch the search"
LOOK = ToolCall("look_around", {})


@pytest.fixture(scope="module")
def home() -> DemoHome:
    return read_demo_home(HOME_FILE)


def record(home: DemoHome, place: HidingPlace, script: list[Turn]) -> DemoRun:
    return record_search(home, place, ScriptedModel(script), MODEL_ID, price_of(MODEL_ID))


def spot(home: DemoHome, spot_id: str) -> HidingPlace:
    return next(place for place in home.hiding_spots if place.id == spot_id)


@pytest.mark.slow
def test_each_spot_can_be_reached_and_is_out_of_sight_of_the_start(home: DemoHome) -> None:
    grid = grid_of(home.house)
    for place in home.hiding_spots:
        assert home.house.room_at(place.position) is not None
        assert grid.path(home.claude_start, place.position), place.id
        assert dogs_in_view(home, place, home.claude_start) == [], place.id


def test_a_place_outside_the_home_is_refused(home: DemoHome) -> None:
    with pytest.raises(ValueError, match="outside the home"):
        with_dog(home, HidingPlace("garden", Point2D(-5.0, 1.0), "In the garden"))


def test_the_agent_gets_the_home_with_north_at_the_top(home: DemoHome) -> None:
    house = mirrored(home, home.house)
    by_id = {room.id: room.inside_point().y for room in house.rooms}

    assert by_id["living"] > by_id["hall"] > by_id["den"]


def test_the_fingerprint_changes_with_the_home(home: DemoHome, tmp_path: Path) -> None:
    changed = json.loads(HOME_FILE.read_text(encoding="utf-8"))
    changed["furniture"][0]["x"] += 0.5
    copy = tmp_path / "home.json"
    copy.write_text(json.dumps(changed), encoding="utf-8")

    assert read_demo_home(copy).fingerprint != home.fingerprint
    assert read_demo_home(HOME_FILE).fingerprint == home.fingerprint


def test_a_search_with_no_find_is_kept_on_the_map_of_the_app(home: DemoHome) -> None:
    study = spot(home, "desk")
    run = record(
        home,
        study,
        [
            ["The hall has many doors.", LOOK],
            ["I try the green room.", ToolCall("go_to", {"place": "Frontier_1"}), LOOK],
            [ToolCall("give_up", {"reason": "test"})],
        ],
    )
    assert run["outcome"] == "gave_up"
    assert run["found_at"] is None
    assert run["home"] == home.fingerprint
    assert run["model"] == MODEL_ID
    assert [step["say"] for step in run["steps"][:2]] == [
        "The hall has many doors.",
        "I try the green room.",
    ]
    assert run["trail"][0] == (home.claude_start.x, home.claude_start.y)
    columns = round(home.size[0] / 0.25)
    seen = {cell for scan in run["scans"] for cell in scan["cells"]}
    for x, y in run["trail"]:
        assert int(y / 0.25) * columns + int(x / 0.25) in seen


def test_a_find_ends_with_the_car_at_the_dog(home: DemoHome) -> None:
    place = HidingPlace("hall-end", Point2D(15.125, 8.375), "At the end of the hall")
    model = ScriptedModel(
        [
            [LOOK],
            ["The dog is at the end of the hall.", LOOK],
            [ToolCall("report_found", {"name": "Dog_1"})],
        ]
    )
    run = record_search(home, place, model, MODEL_ID, price_of(MODEL_ID))

    assert run["outcome"] == "found"
    assert run["dog"] == (15.125, 8.375)
    assert run["found_at"] == 0
    assert Point2D(*run["trail"][-1]).distance_to(place.position) <= AT_THE_DOG_M
    assert run["looks"] == [0, 0]
    assert all("harness" not in step["say"] for step in run["steps"])


def dogs_in_view(home: DemoHome, place: HidingPlace, car: Point2D) -> list[str]:
    seen = DemoWorld(with_dog(home, place), car).look_around()
    return [thing.kind for thing in seen if thing.kind == DOG_KIND]


def test_furniture_hides_the_dog_until_the_car_is_near(home: DemoHome) -> None:
    sofa = spot(home, "sofa")
    across_the_room = Point2D(6.0, 1.5)
    beside_the_sofa = Point2D(0.6, 3.9)

    assert has_clear_line(home.house, across_the_room, sofa.position)
    assert dogs_in_view(home, sofa, across_the_room) == []
    assert dogs_in_view(home, sofa, beside_the_sofa) == [DOG_KIND]


def test_each_step_keeps_the_text_that_the_model_read(home: DemoHome) -> None:
    run = record(home, spot(home, "desk"), [[LOOK], [ToolCall("give_up", {"reason": "test"})]])
    first, second = run["steps"]
    assert first["got"].startswith("Find: Dog")
    assert second["got"].startswith("The car sees")


def test_the_stand_in_finds_a_dog_with_the_real_tools(home: DemoHome) -> None:
    run = record_search(home, spot(home, "desk"), StandInModel(), STAND_IN_ID, FREE)

    assert run["outcome"] == "found"
    assert run["cost_usd"] == 0
    assert "simple program" in run["steps"][0]["say"]


@pytest.mark.parametrize("file", RUN_FILES, ids=lambda file: file.stem)
def test_each_run_of_the_app_is_of_the_home_as_it_is_now(home: DemoHome, file: Path) -> None:
    run: DemoRun = json.loads(file.read_text(encoding="utf-8"))

    assert run["home"] == home.fingerprint, "record the runs again: uv run poe record-demo"
    assert run["model"] in {STAND_IN_ID, MODEL_ID}


def test_only_the_demo_tells_of_visitors_and_hidden_things(home: DemoHome) -> None:
    prompts: list[str] = []
    for demo in (True, False):
        model = ScriptedModel([[ToolCall("give_up", {"reason": "test"})]])
        explore(
            MappingWorld(home.house, home.claude_start),
            "Dog",
            model,
            notes=HomeNotes(),
            demo=demo,
        )
        prompts.append(str(model.requests[0]))
    assert [VISITOR_LINE in prompt for prompt in prompts] == [True, False]


def test_a_model_error_makes_no_record(home: DemoHome) -> None:
    with pytest.raises(RuntimeError, match="ended with an error"):
        record(home, spot(home, "desk"), [])
