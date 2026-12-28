import math

import pytest
from car_core import Detection, House, Item, NavStatus, Opening, Point2D, Pose2D, Room
from car_sim import (
    FIND_CHANCES,
    P_PHANTOM,
    Detector,
    Fault,
    Faults,
    HouseWorld,
    MappingWorld,
    find_chance,
    is_small_object,
)

MANY = 2000
RATE_BOUND = 0.03

HALL = Room(
    "hall",
    "LivingRoom",
    (Point2D(0.0, 0.0), Point2D(12.0, 0.0), Point2D(12.0, 3.0), Point2D(0.0, 3.0)),
)
SIDE_ROOM = Room(
    "side",
    "Bedroom",
    (Point2D(0.0, 3.0), Point2D(12.0, 3.0), Point2D(12.0, 6.0), Point2D(0.0, 6.0)),
)
TABLE = Item("DiningTable|1", "DiningTable", Point2D(11.625, 1.625), 0.4, "hall")
MUG = Item("Mug|1", "Mug", Point2D(11.625, 1.625), 0.85, "hall", holder_id="DiningTable|1")
SOFA = Item("Sofa|1", "Sofa", Point2D(1.0, 1.0), 0.4, "hall")
FRIDGE = Item("Fridge|1", "Fridge", Point2D(11.0, 0.5), 0.9, "hall")
EGG_IN_FRIDGE = Item("Egg|1", "Egg", Point2D(11.0, 0.5), 0.5, "hall", holder_id="Fridge|1")
BED = Item("Bed|1", "Bed", Point2D(11.0, 4.5), 0.3, "side")
BOOK_ON_BED = Item("Book|1", "Book", Point2D(11.0, 4.5), 0.6, "side", holder_id="Bed|1")
DOOR = Opening("hall", "side", Point2D(5.0, 3.0), Point2D(6.0, 3.0))
A_CELL_CENTRE_DISTANCE_IN_EACH_BAND = (0.5, 1.25, 1.75, 2.5, 4.0, 6.5, 10.0)


def house(*items: Item) -> House:
    return House((HALL, SIDE_ROOM), (), (TABLE, MUG, SOFA, *items))


def at(distance: float) -> Point2D:
    return Point2D(MUG.position.x - distance, MUG.position.y)


def mug_seen(world: HouseWorld) -> bool:
    return Detection("Mug", MUG.position) in world.look_around()


def test_the_bands_cover_each_distance_and_take_the_chances_of_decision_0035() -> None:
    assert [chance for _, chance in FIND_CHANCES] == [0.33, 0.35, 0.32, 0.25, 0.18, 0.12, 0.08]
    assert find_chance(0.0) == 0.33
    assert find_chance(1.0) == 0.35
    assert find_chance(7.99) == 0.12
    assert find_chance(100.0) == 0.08


@pytest.mark.parametrize("distance", A_CELL_CENTRE_DISTANCE_IN_EACH_BAND)
def test_looks_find_a_small_object_at_the_chance_of_its_distance_band(distance: float) -> None:
    finds = sum(
        mug_seen(HouseWorld(house(), at(distance), detector=Detector(f"band {n}")))
        for n in range(MANY)
    )

    assert abs(finds / MANY - find_chance(distance)) < RATE_BOUND


def test_a_second_look_from_the_same_cell_gives_the_same_answer() -> None:
    answers: list[bool] = []
    for n in range(200):
        world = HouseWorld(house(), at(1.25), detector=Detector(f"same {n}"))
        first = mug_seen(world)
        assert mug_seen(world) == first
        answers.append(first)

    assert any(answers)
    assert not all(answers)


def test_a_look_from_another_cell_draws_again() -> None:
    both = 0
    for n in range(MANY):
        world = HouseWorld(house(), at(1.25), detector=Detector(f"other {n}"))
        first = mug_seen(world)
        assert world.go_to(Pose2D(at(1.5).x, at(1.5).y), timeout_s=600.0).status is (
            NavStatus.ARRIVED
        )
        both += first and mug_seen(world)

    assert abs(both / MANY - 0.35**2) < RATE_BOUND


def test_the_furniture_of_the_room_comes_back_from_each_look() -> None:
    for n in range(100):
        seen = HouseWorld(house(), at(10.0), detector=Detector(f"table {n}")).look_around()
        assert Detection("DiningTable", TABLE.position) in seen
        assert Detection("Sofa", SOFA.position) in seen


def test_a_wall_hides_a_small_object_and_a_fridge_holds_its_egg() -> None:
    items = (FRIDGE, EGG_IN_FRIDGE, BED, BOOK_ON_BED)
    for n in range(300):
        seen = HouseWorld(house(*items), at(0.5), detector=Detector(f"wall {n}")).look_around()
        assert all(thing.kind not in {"Egg", "Book", "Bed"} for thing in seen)


def test_through_a_door_a_small_object_can_be_found() -> None:
    desk = Item("Desk|1", "Desk", Point2D(5.625, 4.875), 0.4, "side")
    pen = Item("Pen|1", "Pen", desk.position, 0.8, "side", holder_id="Desk|1")
    with_a_door = House((HALL, SIDE_ROOM), (DOOR,), (TABLE, MUG, SOFA, desk, pen))
    finds = sum(
        Detection("Pen", pen.position)
        in HouseWorld(
            with_a_door, Point2D(5.625, 1.875), detector=Detector(f"door {n}")
        ).look_around()
        for n in range(MANY)
    )

    assert abs(finds / MANY - find_chance(3.0)) < RATE_BOUND


def test_only_a_held_thing_of_a_kind_that_is_not_furniture_is_a_small_object() -> None:
    assert is_small_object(MUG)
    assert not is_small_object(TABLE)
    assert not is_small_object(SOFA)


def test_each_look_records_the_ids_of_each_real_item_that_it_returned() -> None:
    for n in range(20):
        world = HouseWorld(house(), at(0.5), detector=Detector(f"ids {n}"), target_kind="Mug")
        looks = [world.look_around() for _ in range(3)]

        assert len(world.returned_ids) == 3
        for seen, ids in zip(looks, world.returned_ids, strict=True):
            assert {"DiningTable|1", "Sofa|1"} <= ids
            assert ("Mug|1" in ids) == (Detection("Mug", MUG.position) in seen)


def misses_at(distance: float) -> tuple[int, int]:
    misses = finds = 0
    for n in range(100):
        world = HouseWorld(house(), at(distance), detector=Detector(f"miss {n}"), target_kind="Mug")
        found = mug_seen(world)
        finds += found
        misses += world.faults_met[Fault.MISSED]
    return misses, finds


def test_a_miss_within_the_old_sight_range_is_counted() -> None:
    misses, finds = misses_at(1.25)

    assert misses + finds == 100
    assert misses > 0


def test_a_miss_beyond_the_old_sight_range_is_not_counted() -> None:
    misses, finds = misses_at(6.5)

    assert misses == 0
    assert 0 < finds < 100


def test_looks_add_a_phantom_at_their_rate_and_draw_it_again_for_each_look() -> None:
    world = HouseWorld(
        house(), Point2D(1.125, 1.125), detector=Detector("phantom"), target_kind="Mug"
    )
    phantoms = 0
    for _ in range(MANY):
        mugs = [thing for thing in world.look_around() if thing.kind == "Mug"]
        assert mugs in ([], [Detection("Mug", SOFA.position)], [Detection("Mug", MUG.position)])
        phantoms += Detection("Mug", SOFA.position) in mugs

    assert abs(phantoms / MANY - P_PHANTOM) < RATE_BOUND
    assert world.faults_met[Fault.PHANTOM] == phantoms


def test_with_no_target_kind_a_look_adds_no_phantom() -> None:
    world = HouseWorld(house(), Point2D(1.125, 1.125), detector=Detector("x", p_phantom=1.0))

    assert all(
        thing.kind != "Mug" or thing.position == MUG.position for thing in world.look_around()
    )


def test_with_faults_the_detector_replaces_the_miss_and_the_phantom_of_the_guess() -> None:
    finds = 0
    phantoms = 0
    for n in range(MANY):
        guess = Faults("Mug", f"guess {n}", p_block=0.0, p_timeout=0.0, p_miss=1.0, p_phantom=1.0)
        world = HouseWorld(
            house(), at(1.25), faults=guess, detector=Detector(f"both {n}"), target_kind="Mug"
        )
        seen = world.look_around()
        finds += Detection("Mug", MUG.position) in seen
        phantoms += Detection("Mug", SOFA.position) in seen

    assert abs(finds / MANY - 0.35) < RATE_BOUND
    assert abs(phantoms / MANY - P_PHANTOM) < RATE_BOUND


def test_with_faults_and_the_detector_a_drive_can_still_be_blocked() -> None:
    blocked = Faults("Mug", "block", p_block=1.0, p_timeout=0.0, p_miss=0.0, p_phantom=0.0)
    world = HouseWorld(house(), at(4.0), faults=blocked, detector=Detector("d"))

    result = world.go_to(Pose2D(at(0.5).x, at(0.5).y), timeout_s=600.0)

    assert result.status is NavStatus.BLOCKED


def test_the_same_seed_gives_the_same_finds_and_another_seed_other_finds() -> None:
    def finds(seed: str) -> list[bool]:
        world = HouseWorld(house(), at(0.25), detector=Detector(seed))
        answers: list[bool] = []
        for step in range(40):
            point = at(0.25 + 0.25 * step)
            world.go_to(Pose2D(point.x, point.y), timeout_s=600.0)
            answers.append(mug_seen(world))
        return answers

    assert finds("seed 1") == finds("seed 1")
    assert finds("seed 1") != finds("seed 2")


def test_a_mapping_world_takes_the_detector_and_keeps_its_floor_things() -> None:
    finds = 0
    for n in range(300):
        world = MappingWorld(house(), at(1.25), detector=Detector(f"map {n}"))
        seen = world.look_around()
        assert Detection("DiningTable", TABLE.position) in seen
        finds += Detection("Mug", MUG.position) in seen

    assert 0 < finds < 300


@pytest.mark.parametrize("probability", [-0.1, 1.1])
def test_the_phantom_probability_must_be_from_0_to_1(probability: float) -> None:
    with pytest.raises(ValueError, match="from 0 to 1"):
        Detector("x", p_phantom=probability)


def test_the_bands_rise_in_distance() -> None:
    uppers = [upper for upper, _ in FIND_CHANCES]

    assert uppers == sorted(uppers)
    assert uppers[-1] == math.inf
