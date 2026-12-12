"""`car_evals/dog.py` adds an item of the kind `Dog` under a coffee table, a dining table, or a
side table in another room than the start, with the table as its holder and its centre 0.2 m
above the floor (decision 0045). `--dog` runs one row of one find for each house. A row of the
`--out` file and the replay file hold the added items in `added`.
"""

import random
from collections.abc import Iterable, Iterator

from car_core import House, Item, Metres
from car_sim import NavGrid

from car_evals.rows import RowTask, is_in_row_view
from car_evals.tasks import MAX_SEED, nearest_viewpoint

DOG_KIND = "Dog"
DOG_CENTRE_HEIGHT_M: Metres = 0.2
TABLE_KINDS = frozenset({"CoffeeTable", "DiningTable", "SideTable"})


def dog_under(table: Item) -> Item:
    return Item(
        id=f"{DOG_KIND}|under|{table.id}",
        kind=DOG_KIND,
        position=table.position,
        height=DOG_CENTRE_HEIGHT_M,
        room_id=table.room_id,
        holder_id=table.id,
    )


def make_dog_task(house: House, house_index: int, seed: int) -> RowTask | None:
    rng = random.Random(seed)
    grid = NavGrid(house)
    centres = grid.centres()
    if not centres:
        return None
    start = rng.choice(centres)
    start_room = house.room_at(start)
    tables = [
        item
        for item in house.items
        if item.kind in TABLE_KINDS
        and item.holder_id is None
        and (start_room is None or item.room_id != start_room.id)
    ]
    rng.shuffle(tables)
    for table in tables:
        dog = dog_under(table)
        with_dog = House(house.rooms, house.openings, (*house.items, dog))
        viewpoint = nearest_viewpoint(with_dog, grid, start, DOG_KIND, is_in_row_view)
        if viewpoint is not None and viewpoint.path_m > 0:
            return RowTask(house_index, start, (DOG_KIND,), seed, added=(dog,))
    return None


def make_dog_tasks(houses: Iterable[House], seed: int) -> Iterator[RowTask]:
    seeds = random.Random(seed)
    for house_index, house in enumerate(houses):
        task = make_dog_task(house, house_index, seeds.randrange(MAX_SEED))
        if task is not None:
            yield task
