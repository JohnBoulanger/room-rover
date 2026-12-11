from pathlib import Path

from car_core import House, Item, Opening, Point2D, Room
from car_sim import DOG, dog_under, hiding_spots, items_in_a_look, read_houses, with_dog

SAMPLE_FILE = Path(__file__).parent / "data" / "procthor_sample.jsonl"
SIGHT_RANGE = 1.5
DOOR_RANGE = 6.0

KITCHEN = Room("kitchen", "Kitchen", (Point2D(0, 0), Point2D(6, 0), Point2D(6, 4), Point2D(0, 4)))
BEDROOM = Room("bedroom", "Bedroom", (Point2D(6, 0), Point2D(10, 0), Point2D(10, 4), Point2D(6, 4)))
DOOR = Opening("kitchen", "bedroom", Point2D(6, 1.5), Point2D(6, 2.5))
KITCHEN_TABLE = Item("DiningTable|1", "DiningTable", Point2D(4.5, 2.0), 0.4, "kitchen")
BEDROOM_TABLE = Item("DiningTable|2", "DiningTable", Point2D(8.0, 2.0), 0.4, "bedroom")
SOFA = Item("Sofa|1", "Sofa", Point2D(1.0, 1.0), 0.4, "kitchen")


def house() -> House:
    return House((KITCHEN, BEDROOM), (DOOR,), (KITCHEN_TABLE, BEDROOM_TABLE, SOFA))


def kinds_seen(home: House, eye: Point2D) -> set[str]:
    return {item.kind for item in items_in_a_look(home, eye, SIGHT_RANGE, DOOR_RANGE)}


def test_the_dog_hides_only_under_a_dining_table_of_a_kitchen_or_a_living_room() -> None:
    assert hiding_spots(house()) == (KITCHEN_TABLE,)
    sample_rooms = [
        {room.id: room.kind for room in home.rooms} for home in read_houses(SAMPLE_FILE)
    ]
    for home, rooms in zip(read_houses(SAMPLE_FILE), sample_rooms, strict=True):
        assert all(rooms[spot.room_id] in {"Kitchen", "LivingRoom"} for spot in hiding_spots(home))


def test_the_dog_lies_under_its_table_on_the_floor() -> None:
    dog = dog_under(KITCHEN_TABLE)

    assert dog.kind == DOG
    assert dog.position == KITCHEN_TABLE.position
    assert dog.room_id == "kitchen"
    assert dog.holder_id == KITCHEN_TABLE.id
    assert dog.height < KITCHEN_TABLE.height


def test_a_look_shows_the_dog_only_within_one_and_a_half_metres() -> None:
    home = with_dog(house(), dog_under(KITCHEN_TABLE))

    assert DOG in kinds_seen(home, Point2D(3.25, 2.0))
    assert DOG not in kinds_seen(home, Point2D(1.0, 2.0))
    assert "Sofa" in kinds_seen(home, Point2D(5.0, 3.5))


def test_a_look_through_a_door_does_not_show_the_dog_but_shows_its_table() -> None:
    home = with_dog(house(), dog_under(KITCHEN_TABLE))

    seen = kinds_seen(home, Point2D(7.75, 2.0))

    assert "DiningTable" in seen
    assert DOG not in seen
