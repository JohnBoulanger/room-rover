import json
from pathlib import Path

import pytest
from car_core import House, Item, Opening, Point2D, Room
from car_evals import PLAIN_LIST_ENTRANT, Outcome
from car_evals.cli import main
from car_evals.dog import DOG_KIND, TABLE_KINDS, dog_under, make_dog_task
from car_evals.rows import house_of_task, is_in_row_view, run_rows
from car_evals.tasks import is_in_view
from car_sim import DEFAULT_SIGHT_RANGE, NavGrid, box_footprint, read_houses

SAMPLE_FILE = Path(__file__).parents[2] / "sim" / "tests" / "data" / "procthor_sample.jsonl"
KITCHEN = Room(
    "kitchen",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
LIVING_ROOM = Room(
    "living",
    "LivingRoom",
    (Point2D(4.0, 0.0), Point2D(9.0, 0.0), Point2D(9.0, 4.0), Point2D(4.0, 4.0)),
)
DOOR = Opening("kitchen", "living", Point2D(4.0, 1.5), Point2D(4.0, 2.5))
TABLE_CENTRE = Point2D(6.5, 2.0)
TABLE = Item(
    "DiningTable|1",
    "DiningTable",
    TABLE_CENTRE,
    0.37,
    "living",
    footprint=box_footprint(TABLE_CENTRE, (1.5, 0.75, 1.0), 0.0),
)
CHAIRS = tuple(
    Item(
        f"Chair|{number}",
        "Chair",
        place,
        0.42,
        "living",
        footprint=box_footprint(place, (0.45, 0.85, 0.45), 0.0),
    )
    for number, place in enumerate((Point2D(6.0, 0.95), Point2D(7.0, 3.05)))
)
HOUSE = House(rooms=(KITCHEN, LIVING_ROOM), openings=(DOOR,), items=(TABLE, *CHAIRS))


def test_the_dog_lies_under_the_table_below_its_top() -> None:
    dog = dog_under(TABLE)

    assert dog.kind == DOG_KIND
    assert dog.position == TABLE.position
    assert dog.holder_id == TABLE.id
    assert dog.height * 2 < TABLE.height * 2
    assert dog.footprint == ()


def test_the_dog_is_in_view_from_each_free_cell_beside_its_table() -> None:
    house = House(HOUSE.rooms, HOUSE.openings, (*HOUSE.items, dog_under(TABLE)))
    grid = NavGrid(house)
    dog = house.items[-1]

    beside = [
        centre
        for centre in grid.centres()
        if centre.distance_to(TABLE_CENTRE) < 1.2 and house.room_at(centre) == LIVING_ROOM
    ]

    assert beside
    assert all(is_in_view(house, centre, dog) for centre in beside)
    stop = grid.path(Point2D(1.0, 2.0), TABLE_CENTRE)
    assert stop is not None
    assert stop[-1].distance_to(TABLE_CENTRE) <= DEFAULT_SIGHT_RANGE
    assert is_in_view(house, stop[-1], dog)


def test_the_dog_is_not_seen_through_a_door_or_from_far_in_its_room() -> None:
    house = House(HOUSE.rooms, HOUSE.openings, (*HOUSE.items, dog_under(TABLE)))
    dog = house.items[-1]

    assert not is_in_row_view(house, Point2D(3.5, 2.0), dog)
    assert not is_in_view(house, Point2D(8.8, 0.2), dog)


def test_a_dog_task_starts_in_another_room_and_the_dog_is_out_of_sight() -> None:
    for seed in range(20):
        task = make_dog_task(HOUSE, 0, seed)
        if task is None:
            continue
        house = house_of_task(task, HOUSE)
        dog = house.items[-1]
        assert task.targets == (DOG_KIND,)
        assert house.room_at(task.start) == KITCHEN
        assert not is_in_row_view(house, task.start, dog)


def test_a_house_with_no_table_gives_no_dog_task() -> None:
    house = House(HOUSE.rooms, HOUSE.openings, CHAIRS)

    assert all(make_dog_task(house, 0, seed) is None for seed in range(10))


def test_the_plain_list_drives_beside_the_table_and_finds_the_dog() -> None:
    task = next(task for seed in range(20) if (task := make_dog_task(HOUSE, 0, seed)) is not None)

    (trial,) = run_rows([task], [HOUSE], [PLAIN_LIST_ENTRANT])

    (find,) = trial.finds
    assert find.outcome is Outcome.SUCCESS
    assert all(not NavGrid(HOUSE).is_blocked(point) for point in trial.trail)


def test_the_tables_of_the_sample_houses_are_kinds_that_a_dog_can_lie_under() -> None:
    kinds = {item.kind for house in read_houses(SAMPLE_FILE) for item in house.items}

    assert TABLE_KINDS & kinds


def test_the_dog_option_writes_one_row_of_one_dog_for_each_house(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "dog.json"

    main([str(SAMPLE_FILE), "--houses", "3", "--dog", "--out", str(out)])

    printed = capsys.readouterr().out
    assert "row of 1" in printed
    rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    assert rows
    for row in rows:
        assert row["targets"] == [DOG_KIND]
        (added,) = row["added"]
        assert added["kind"] == DOG_KIND
        assert added["holder_id"].split("|")[0] in TABLE_KINDS
