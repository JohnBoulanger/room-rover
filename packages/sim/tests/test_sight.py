from pathlib import Path

from car_core import House, Item, Opening, Point2D, Room
from car_sim import has_clear_line, items_in_the_open, read_houses, visible_items
from car_sim.sight import is_shut_in

SAMPLE_FILE = Path(__file__).parent / "data" / "procthor_sample.jsonl"

KITCHEN = Room(
    "kitchen",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
L_SHAPED_LIVING_ROOM = Room(
    "living",
    "LivingRoom",
    (
        Point2D(4.0, 0.0),
        Point2D(8.0, 0.0),
        Point2D(8.0, 4.0),
        Point2D(6.0, 4.0),
        Point2D(6.0, 2.0),
        Point2D(4.0, 2.0),
    ),
)
DOOR = Opening("kitchen", "living", Point2D(4.0, 0.5), Point2D(4.0, 1.5))
SIGHT_RANGE = 1.5


def house(*items: Item, openings: tuple[Opening, ...] = (DOOR,)) -> House:
    return House(rooms=(KITCHEN, L_SHAPED_LIVING_ROOM), openings=openings, items=items)


def test_a_line_inside_one_room_is_clear() -> None:
    assert has_clear_line(house(), Point2D(0.5, 0.5), Point2D(3.5, 3.5))


def test_a_line_to_the_eye_itself_is_clear() -> None:
    assert has_clear_line(house(), Point2D(0.5, 0.5), Point2D(0.5, 0.5))


def test_a_wall_blocks_the_line() -> None:
    assert not has_clear_line(house(), Point2D(3.5, 1.8), Point2D(4.5, 1.8))


def test_a_line_through_the_door_hole_is_clear_in_both_directions() -> None:
    assert has_clear_line(house(), Point2D(3.5, 1.0), Point2D(4.5, 1.0))
    assert has_clear_line(house(), Point2D(4.5, 1.0), Point2D(3.5, 1.0))


def test_a_slanted_line_that_misses_the_door_hole_is_blocked() -> None:
    assert has_clear_line(house(), Point2D(3.5, 1.0), Point2D(4.5, 1.3))
    assert not has_clear_line(house(), Point2D(3.5, 1.0), Point2D(4.2, 1.9))


def test_a_door_between_other_rooms_does_not_open_the_wall() -> None:
    door_to_a_bedroom = Opening("kitchen", "bedroom", DOOR.start, DOOR.end)

    assert not has_clear_line(
        house(openings=(door_to_a_bedroom,)), Point2D(3.5, 1.0), Point2D(4.5, 1.0)
    )


def test_a_line_across_the_notch_of_an_l_shaped_room_is_blocked() -> None:
    assert has_clear_line(house(), Point2D(5.0, 1.5), Point2D(7.0, 1.5))
    assert not has_clear_line(house(), Point2D(5.0, 1.5), Point2D(7.0, 3.5))


def test_an_eye_or_a_target_outside_the_house_has_no_clear_line() -> None:
    assert not has_clear_line(house(), Point2D(-1.0, 1.0), Point2D(1.0, 1.0))
    assert not has_clear_line(house(), Point2D(1.0, 1.0), Point2D(-1.0, 1.0))


def test_an_eye_on_the_line_of_a_wall_sees_its_own_room_and_through_the_door_only() -> None:
    on_the_wall_line = Point2D(4.0, 1.8)
    on_the_door_line = Point2D(4.0, 1.0)

    assert house().room_at(on_the_wall_line) == L_SHAPED_LIVING_ROOM
    assert has_clear_line(house(), on_the_wall_line, Point2D(5.0, 1.8))
    assert not has_clear_line(house(), on_the_wall_line, Point2D(3.0, 1.8))
    assert has_clear_line(house(), on_the_door_line, Point2D(3.0, 1.0))


def test_a_small_item_on_furniture_is_visible_up_to_the_sight_range() -> None:
    counter = Item("CounterTop|1", "CounterTop", Point2D(2.5, 1.0), 0.9, "kitchen")
    near = Item("Mug|1", "Mug", Point2D(2.0, 1.0), 1.0, "kitchen", "CounterTop|1")
    at_the_range = Item("Cup|1", "Cup", Point2D(2.5, 1.0), 1.0, "kitchen", "CounterTop|1")
    too_far = Item("Bowl|1", "Bowl", Point2D(2.6, 1.0), 1.0, "kitchen", "CounterTop|1")

    seen = visible_items(
        house(counter, near, at_the_range, too_far), Point2D(1.0, 1.0), SIGHT_RANGE
    )

    assert seen == (counter, near, at_the_range)


def test_an_item_on_the_floor_is_visible_from_each_point_of_its_room_and_only_there() -> None:
    far_in_the_kitchen = Item("Fridge|1", "Fridge", Point2D(3.8, 3.8), 0.9, "kitchen")
    round_the_corner = Item("Sofa|1", "Sofa", Point2D(7.0, 3.5), 0.4, "living")
    other_room = house(far_in_the_kitchen, round_the_corner)

    assert visible_items(other_room, Point2D(0.2, 0.2), SIGHT_RANGE) == (far_in_the_kitchen,)
    assert visible_items(other_room, Point2D(4.5, 1.5), SIGHT_RANGE) == (round_the_corner,)
    assert not has_clear_line(other_room, Point2D(4.5, 1.5), round_the_corner.position)


def test_an_item_behind_a_wall_is_not_visible_and_one_behind_the_door_is() -> None:
    behind_the_wall = Item("Sofa|1", "Sofa", Point2D(4.2, 1.9), 0.4, "living")
    behind_the_door = Item("Box|1", "Box", Point2D(4.5, 1.0), 0.2, "living")

    seen = visible_items(house(behind_the_wall, behind_the_door), Point2D(3.5, 1.0), SIGHT_RANGE)

    assert seen == (behind_the_door,)


def test_an_item_in_a_fridge_is_not_visible_and_an_item_on_a_table_is() -> None:
    fridge = Item("Fridge|1", "Fridge", Point2D(1.0, 2.0), 0.9, "kitchen")
    egg = Item("Egg|1", "Egg", Point2D(1.0, 2.0), 1.2, "kitchen", holder_id="Fridge|1")
    table = Item("DiningTable|1", "DiningTable", Point2D(2.0, 1.0), 0.4, "kitchen")
    mug = Item("Mug|1", "Mug", Point2D(2.1, 1.1), 0.85, "kitchen", holder_id="DiningTable|1")

    seen = visible_items(house(fridge, egg, table, mug), Point2D(1.0, 1.0), SIGHT_RANGE)

    assert seen == (fridge, table, mug)


def test_the_items_in_the_open_are_all_items_but_the_ones_in_a_fridge_or_a_drawer() -> None:
    fridge = Item("Fridge|1", "Fridge", Point2D(1.0, 2.0), 0.9, "kitchen")
    egg = Item("Egg|1", "Egg", Point2D(1.0, 2.0), 1.2, "kitchen", holder_id="Fridge|1")
    dresser = Item("Dresser|1", "Dresser", Point2D(7.0, 1.0), 0.35, "living")
    watch_in_a_drawer = Item("Watch|1", "Watch", Point2D(7.0, 1.0), 0.46, "living", "Dresser|1")
    remote_on_top = Item(
        "RemoteControl|1", "RemoteControl", Point2D(7.1, 1.0), 0.71, "living", "Dresser|1"
    )

    in_the_open = items_in_the_open(house(fridge, egg, dresser, watch_in_a_drawer, remote_on_top))

    assert in_the_open == (fridge, dresser, remote_on_top)


def test_an_item_in_a_drawer_of_a_dresser_is_not_visible_and_an_item_on_top_is() -> None:
    dresser = Item("Dresser|1", "Dresser", Point2D(2.0, 1.0), 0.35, "kitchen")
    watch_in_a_drawer = Item("Watch|1", "Watch", Point2D(2.0, 1.0), 0.46, "kitchen", "Dresser|1")
    remote_on_top = Item(
        "RemoteControl|1", "RemoteControl", Point2D(2.1, 1.0), 0.71, "kitchen", "Dresser|1"
    )

    seen = visible_items(
        house(dresser, watch_in_a_drawer, remote_on_top), Point2D(1.0, 1.0), SIGHT_RANGE
    )

    assert seen == (dresser, remote_on_top)


def test_a_flat_item_on_top_of_a_dresser_is_visible_when_its_centre_is_just_below_the_top() -> None:
    dresser = Item("Dresser|1", "Dresser", Point2D(2.0, 1.0), 0.35, "kitchen")
    key_chain = Item("KeyChain|1", "KeyChain", Point2D(2.0, 1.0), 0.695, "kitchen", "Dresser|1")
    watch_in_the_top_drawer = Item(
        "Watch|1", "Watch", Point2D(2.0, 1.0), 0.63, "kitchen", "Dresser|1"
    )

    seen = visible_items(
        house(dresser, key_chain, watch_in_the_top_drawer), Point2D(1.0, 1.0), SIGHT_RANGE
    )

    assert seen == (dresser, key_chain)


def test_an_item_on_a_low_shelf_of_open_furniture_is_visible() -> None:
    tv_stand = Item("TVStand|1", "TVStand", Point2D(2.0, 1.0), 0.3, "kitchen")
    book_on_the_low_shelf = Item("Book|1", "Book", Point2D(2.0, 1.0), 0.2, "kitchen", "TVStand|1")

    seen = visible_items(house(tv_stand, book_on_the_low_shelf), Point2D(1.0, 1.0), SIGHT_RANGE)

    assert seen == (tv_stand, book_on_the_low_shelf)


def test_the_sample_houses_have_items_in_a_fridge_and_in_a_drawer_and_no_look_shows_them() -> None:
    shut_in: list[Item] = []
    for sample in read_houses(SAMPLE_FILE):
        item_by_id = {item.id: item for item in sample.items}
        for item in sample.items:
            if item.holder_id is not None and is_shut_in(item, item_by_id[item.holder_id]):
                shut_in.append(item)
                assert item not in visible_items(sample, item.position, SIGHT_RANGE)

    holder_kinds = {item.holder_id.split("|")[0] for item in shut_in if item.holder_id is not None}
    assert holder_kinds == {"Fridge", "Dresser"}
