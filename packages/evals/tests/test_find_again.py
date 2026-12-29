import random
from dataclasses import replace
from itertools import islice
from pathlib import Path

import pytest
from car_agent import DEFAULT_LIMITS, ScriptedModel
from car_core import (
    FURNITURE_KINDS,
    Car,
    Detection,
    House,
    Item,
    Opening,
    Point2D,
    Pose2D,
    Room,
    Sighting,
)
from car_evals import (
    BASELINES,
    FOUND_TOLERANCE,
    Entrant,
    HomeMap,
    Outcome,
    Price,
    Report,
    SearchTask,
    TaskKind,
    find_again_task,
    house_with_moves,
    is_valid_task,
    known_part,
    make_tasks,
    model_entrant,
    nearest_room_first,
    run_task,
    tour,
)
from car_evals.baselines import NAV_TIMEOUT_S
from car_sim import HouseWorld, NavGrid, read_houses

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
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
DOOR = Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
TABLE = Item("DiningTable|1", "DiningTable", Point2D(2.0, 3.5), 0.4, "kitchen")
MUG = Item("Mug|1", "Mug", Point2D(2.1, 3.6), 0.85, "kitchen", holder_id="DiningTable|1")
BOX_ON_THE_TABLE = Item(
    "Box|1", "Box", Point2D(1.9, 3.4), 0.85, "kitchen", holder_id="DiningTable|1"
)
FRIDGE = Item("Fridge|1", "Fridge", Point2D(0.4, 0.4), 0.9, "kitchen")
EGG_IN_THE_FRIDGE = Item("Egg|1", "Egg", Point2D(0.4, 0.4), 1.0, "kitchen", holder_id="Fridge|1")
SOFA = Item("Sofa|1", "Sofa", Point2D(7.0, 3.5), 0.4, "living")
REMOTE = Item(
    "RemoteControl|1", "RemoteControl", Point2D(7.25, 3.5), 0.85, "living", holder_id="Sofa|1"
)
FLOOR_LAMP = Item("FloorLamp|1", "FloorLamp", Point2D(5.0, 0.5), 0.9, "living")
HOUSE = House(
    (KITCHEN, LIVING_ROOM),
    (DOOR,),
    (TABLE, MUG, BOX_ON_THE_TABLE, FRIDGE, EGG_IN_THE_FRIDGE, SOFA, REMOTE, FLOOR_LAMP),
)
GRID = NavGrid(HOUSE)
KITCHEN_CORNER = Point2D(0.6, 0.6)
HAIKU = Price(input_usd=0.10, output_usd=0.50, cache_read_usd=0.01)


def task(target_kind: str, seed: int = 1) -> SearchTask:
    return SearchTask(0, KITCHEN_CORNER, target_kind, TaskKind.FIND_ONE, seed)


def test_a_find_again_task_starts_where_the_tour_ended_and_is_the_same_for_the_same_seed() -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)
    nearest_room_first(world, HomeMap(known_part(HOUSE), GRID), "RemoteControl", random.Random(1))

    again = find_again_task(task("RemoteControl"), HOUSE)

    assert again is not None
    assert again == find_again_task(task("RemoteControl"), HOUSE)
    assert again.kind is TaskKind.FIND_AGAIN
    assert (again.house_index, again.seed) == (0, 1)
    assert again.start == Point2D(world.pose().x, world.pose().y)
    assert again.target_kind == "Mug"


def test_the_sightings_of_the_tour_are_the_small_things_that_its_looks_returned() -> None:
    _, sightings = tour(task("RemoteControl"), HOUSE, GRID)

    assert sightings == (
        Sighting("Mug", MUG.position),
        Sighting("RemoteControl", REMOTE.position),
    )


def test_a_task_whose_tour_saw_no_other_small_thing_gives_no_find_again_task() -> None:
    end, sightings = tour(task("Mug"), HOUSE, GRID)

    assert sightings == (Sighting("Mug", MUG.position),)
    assert end.distance_to(TABLE.position) < 1.5
    assert find_again_task(task("Mug"), HOUSE) is None


def test_the_second_target_is_a_sighting_of_the_tour_and_never_the_first_target() -> None:
    houses = list(read_houses(SAMPLE_FILE))
    tasks = list(islice(make_tasks(houses, 3, seed=1), 9))
    pairs = [(first, find_again_task(first, houses[first.house_index])) for first in tasks]
    made = [(first, again) for first, again in pairs if again is not None]

    assert len(made) >= 6
    for first, again in made:
        house = houses[first.house_index]
        assert again.target_kind != first.target_kind
        assert again.target_kind in {sighting.kind for sighting in again.sightings}
        assert all(sighting.kind not in FURNITURE_KINDS for sighting in again.sightings)
        assert is_valid_task(again, house, NavGrid(house))


def test_with_memory_only_the_model_agent_gets_the_sightings_and_each_trial_records_them() -> None:
    again = find_again_task(task("RemoteControl"), HOUSE)
    assert again is not None
    model = ScriptedModel(["I stop.", "I stop."])
    entrant = model_entrant(model, HAIKU, DEFAULT_LIMITS)

    with_memory = run_task(again, HOUSE, (*BASELINES, entrant), memory=True)
    without = run_task(again, HOUSE, (*BASELINES, entrant))

    assert [trial.memory for trial in with_memory] == [(), (), (), again.sightings]
    assert [trial.memory for trial in without] == [(), (), (), ()]
    first_messages = [
        request.messages[0]["content"][0].get("text", "") for request in model.requests
    ]
    assert first_messages[0].endswith(
        "In an earlier search, the car saw:\n  Mug at (2.10, 3.60), next to DiningTable_1."
    )
    assert "earlier search" not in first_messages[1]
    assert [trial.path_m for trial in with_memory[:3]] == [trial.path_m for trial in without[:3]]


def sample_find_again_tasks(*, moved: bool) -> list[tuple[SearchTask, House]]:
    houses = list(read_houses(SAMPLE_FILE))
    made = [
        (find_again_task(first, houses[first.house_index], moved=moved), houses[first.house_index])
        for first in islice(make_tasks(houses, 3, seed=1), 9)
    ]
    return [(again, house) for again, house in made if again is not None]


@pytest.mark.slow
def test_moved_targets_are_the_same_for_the_same_seed_and_only_some_tasks_move() -> None:
    with_moves = sample_find_again_tasks(moved=True)

    assert with_moves == sample_find_again_tasks(moved=True)
    assert [bool(again.moved) for again, _ in with_moves] == [
        False,
        False,
        True,
        True,
        True,
        True,
        True,
        True,
    ]


def test_a_moved_target_lies_on_furniture_in_another_room_away_from_each_sighting() -> None:
    for again, house in sample_find_again_tasks(moved=True):
        before = {item.id: item for item in house.items}
        for item in again.moved:
            holder = before[item.holder_id or ""]
            assert item.kind == again.target_kind
            assert holder.kind in FURNITURE_KINDS
            assert item.position == holder.position
            assert item.room_id == holder.room_id != before[item.id].room_id
            assert all(
                sighting.position.distance_to(item.position) > FOUND_TOLERANCE
                for sighting in again.sightings
                if sighting.kind == again.target_kind
            )


def test_a_move_keeps_the_task_and_the_sightings_of_the_tour() -> None:
    with_moves = sample_find_again_tasks(moved=True)
    without = sample_find_again_tasks(moved=False)

    assert [again.moved for again, _ in without] == [()] * len(without)
    assert [replace(again, moved=()) for again, _ in with_moves] == [again for again, _ in without]


def reports_the_sighting(again: SearchTask) -> Entrant:
    def search(car: Car, _home: HomeMap, target_kind: str, _rng: random.Random) -> Report:
        place = next(
            sighting.position for sighting in again.sightings if sighting.kind == target_kind
        )
        car.go_to(Pose2D(place.x, place.y), timeout_s=NAV_TIMEOUT_S)
        car.look_around()
        return Report(Detection(target_kind, place))

    return Entrant("reports the sighting", search)


@pytest.mark.slow
def test_the_second_search_of_a_moved_task_is_valid_and_the_old_place_is_a_false_find() -> None:
    moved = [(again, house) for again, house in sample_find_again_tasks(moved=True) if again.moved]

    for again, house in moved:
        phase_two = house_with_moves(house, again)
        in_place = replace(again, moved=())
        assert is_valid_task(again, phase_two, NavGrid(phase_two))
        assert [
            trial.outcome for trial in run_task(again, house, [reports_the_sighting(again)])
        ] == [Outcome.FALSE_FIND]
        assert [
            trial.outcome for trial in run_task(in_place, house, [reports_the_sighting(again)])
        ] == [Outcome.SUCCESS]
