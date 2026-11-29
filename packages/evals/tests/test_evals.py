import math
import random
from collections.abc import Sequence

import pytest
from car_core import Car, Detection, House, Item, Opening, Point2D, Room
from car_evals import (
    BASELINES,
    FOUND_TOLERANCE,
    Condition,
    Entrant,
    HomeMap,
    Outcome,
    Report,
    Searcher,
    SearchTask,
    TaskKind,
    Trial,
    grade,
    is_valid_task,
    known_part,
    make_task,
    make_tasks,
    nearest_room_first,
    nearest_viewpoint,
    perfect,
    random_room_order,
    run_task,
    run_tasks,
    searcher_rng,
    summarise,
    target_kinds,
)
from car_sim import HouseWorld, NavGrid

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
BEDROOM_WITH_NO_DOOR = Room(
    "bedroom",
    "Bedroom",
    (Point2D(8.0, 0.0), Point2D(12.0, 0.0), Point2D(12.0, 4.0), Point2D(8.0, 4.0)),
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
BED = Item("Bed|1", "Bed", Point2D(10.0, 2.0), 0.3, "bedroom")
PILLOW = Item("Pillow|1", "Pillow", Point2D(10.1, 2.1), 0.7, "bedroom", holder_id="Bed|1")
ITEMS = (
    TABLE,
    MUG,
    BOX_ON_THE_TABLE,
    FRIDGE,
    EGG_IN_THE_FRIDGE,
    SOFA,
    REMOTE,
    FLOOR_LAMP,
    BED,
    PILLOW,
)

KITCHEN_CORNER = Point2D(0.6, 0.6)
KITCHEN_CORNER_CELL_CENTRE = Point2D(0.625, 0.625)
TWO_CELLS_FROM_A_VIEW_OF_THE_MUG = Point2D(0.1, 3.6)
IN_VIEW_OF_THE_MUG = Point2D(0.6, 3.6)
IN_LIVING_ROOM = Point2D(7.1, 0.6)
AT_THE_SOFA = (Point2D(7.125, 3.375),)
AT_THE_TABLE = (Point2D(1.875, 3.375),)
AT_THE_FRIDGE = (Point2D(0.375, 0.375),)
REACHABLE_FURNITURE = 3
LOOK_SECONDS = 2 * math.pi
SPEED_MPS = 0.3


def home(*extra_items: Item) -> House:
    return House(
        rooms=(KITCHEN, LIVING_ROOM, BEDROOM_WITH_NO_DOOR),
        openings=(DOOR,),
        items=(*ITEMS, *extra_items),
    )


HOUSE = home()
GRID = NavGrid(HOUSE)
KNOWN_MAP = HomeMap(known_part(HOUSE), GRID)
ROOMS_MAP = HomeMap(known_part(HOUSE, Condition.ROOMS), GRID)
FULL_MAP = HomeMap(HOUSE, GRID)


def report_of(item: Item) -> Report:
    return Report(Detection(item.kind, item.position))


def remote_at(position: Point2D) -> Report:
    return Report(Detection("RemoteControl", position))


def task(start: Point2D, target_kind: str, seed: int = 1) -> SearchTask:
    return SearchTask(0, start, target_kind, TaskKind.FIND_ONE, seed)


def seed_with_first_room(room_id: str) -> int:
    for seed in range(100):
        order = ["kitchen", "living"]
        random.Random(seed).shuffle(order)
        if order[0] == room_id:
            return seed
    raise AssertionError(room_id)


def test_the_known_part_of_a_house_is_its_rooms_openings_and_floor_furniture() -> None:
    known = known_part(HOUSE)

    assert known.rooms == HOUSE.rooms
    assert known.openings == HOUSE.openings
    assert known.items == (TABLE, FRIDGE, SOFA, BED)


def test_the_known_part_in_the_rooms_condition_has_the_rooms_and_openings_and_no_items() -> None:
    known = known_part(HOUSE, Condition.ROOMS)

    assert known == House(HOUSE.rooms, HOUSE.openings, ())


def test_a_target_kind_is_a_small_object_that_furniture_holds_in_the_open() -> None:
    assert target_kinds(HOUSE) == ("Mug", "Pillow", "RemoteControl")


def test_the_nearest_viewpoint_is_the_start_when_the_target_is_in_view() -> None:
    viewpoint = nearest_viewpoint(HOUSE, GRID, IN_VIEW_OF_THE_MUG, "Mug")

    assert viewpoint is not None
    assert viewpoint.position == Point2D(0.625, 3.625)
    assert viewpoint.path_m == 0.0


def test_the_nearest_viewpoint_is_the_first_cell_on_the_way_that_sees_the_target() -> None:
    viewpoint = nearest_viewpoint(HOUSE, GRID, TWO_CELLS_FROM_A_VIEW_OF_THE_MUG, "Mug")

    assert viewpoint is not None
    assert viewpoint.position == Point2D(0.625, 3.625)
    assert viewpoint.path_m == pytest.approx(0.5)


@pytest.mark.parametrize("target_kind", ["Statue", "Egg", "Pillow"])
def test_there_is_no_viewpoint_for_a_target_that_no_look_can_return(target_kind: str) -> None:
    assert nearest_viewpoint(HOUSE, GRID, KITCHEN_CORNER, target_kind) is None


def test_a_task_is_valid_when_the_car_must_drive_to_see_a_small_object() -> None:
    assert is_valid_task(task(KITCHEN_CORNER, "RemoteControl"), HOUSE, GRID)


@pytest.mark.parametrize(
    ("start", "target_kind"),
    [
        (KITCHEN_CORNER, "Sofa"),
        (KITCHEN_CORNER, "Box"),
        (KITCHEN_CORNER, "FloorLamp"),
        (KITCHEN_CORNER, "Egg"),
        (KITCHEN_CORNER, "Pillow"),
        (IN_VIEW_OF_THE_MUG, "Mug"),
    ],
)
def test_a_task_is_not_valid_for_furniture_a_hidden_target_or_a_target_in_view(
    start: Point2D, target_kind: str
) -> None:
    assert not is_valid_task(task(start, target_kind), HOUSE, GRID)


def test_make_task_gives_a_valid_task_and_the_same_task_for_the_same_seed() -> None:
    first = make_task(HOUSE, 4, seed=7)
    second = make_task(HOUSE, 4, seed=7)

    assert first is not None
    assert first == second
    assert first.house_index == 4
    assert first.kind is TaskKind.FIND_ONE
    assert first.seed == 7
    assert is_valid_task(first, HOUSE, GRID)


def test_make_task_gives_none_for_a_house_with_no_small_objects_or_no_floor() -> None:
    furniture_only = House(HOUSE.rooms, HOUSE.openings, (TABLE, SOFA))
    no_floor = House(rooms=(), openings=(), items=())

    assert make_task(furniture_only, 0, seed=1) is None
    assert make_task(no_floor, 0, seed=1) is None


def test_make_tasks_numbers_the_houses_and_repeats_with_the_same_seed() -> None:
    furniture_only = House(HOUSE.rooms, HOUSE.openings, (TABLE, SOFA))
    houses = (HOUSE, furniture_only, HOUSE)

    tasks = list(make_tasks(houses, tasks_per_house=2, seed=3))

    assert [made.house_index for made in tasks] == [0, 0, 2, 2]
    assert tasks == list(make_tasks(houses, tasks_per_house=2, seed=3))
    assert len({made.seed for made in tasks}) == len(tasks)


def test_no_report_is_graded_as_not_found() -> None:
    assert grade(Report(found=None), "RemoteControl", HOUSE, AT_THE_SOFA) is Outcome.NOT_FOUND


def test_a_report_at_a_target_that_the_car_saw_is_a_success_within_the_tolerance() -> None:
    at_the_tolerance = Point2D(REMOTE.position.x + FOUND_TOLERANCE, REMOTE.position.y)

    assert grade(report_of(REMOTE), "RemoteControl", HOUSE, AT_THE_SOFA) is Outcome.SUCCESS
    assert (
        grade(remote_at(at_the_tolerance), "RemoteControl", HOUSE, AT_THE_SOFA) is Outcome.SUCCESS
    )


def test_a_report_away_from_each_target_is_a_false_find() -> None:
    too_far = Point2D(REMOTE.position.x + FOUND_TOLERANCE + 0.1, REMOTE.position.y)

    assert grade(remote_at(too_far), "RemoteControl", HOUSE, AT_THE_SOFA) is Outcome.FALSE_FIND
    assert grade(report_of(MUG), "RemoteControl", HOUSE, AT_THE_TABLE) is Outcome.FALSE_FIND


def test_a_report_of_the_furniture_next_to_the_target_is_a_false_find() -> None:
    assert SOFA.position.distance_to(REMOTE.position) <= FOUND_TOLERANCE
    assert grade(report_of(SOFA), "RemoteControl", HOUSE, AT_THE_SOFA) is Outcome.FALSE_FIND


def test_a_report_of_another_kind_at_the_position_of_the_target_is_a_false_find() -> None:
    book = Item("Book|1", "Book", REMOTE.position, 0.85, "living", holder_id="Sofa|1")
    house = home(book)

    assert grade(report_of(book), "RemoteControl", house, AT_THE_SOFA) is Outcome.FALSE_FIND
    assert grade(report_of(REMOTE), "RemoteControl", house, AT_THE_SOFA) is Outcome.SUCCESS


@pytest.mark.parametrize("looked_from", [(), AT_THE_TABLE, (*AT_THE_TABLE, *AT_THE_FRIDGE)])
def test_a_correct_position_is_a_false_find_when_no_look_saw_the_target(
    looked_from: tuple[Point2D, ...],
) -> None:
    assert grade(report_of(REMOTE), "RemoteControl", HOUSE, looked_from) is Outcome.FALSE_FIND


def test_a_look_at_a_place_counts_also_when_other_looks_came_before() -> None:
    looked_from = (*AT_THE_FRIDGE, *AT_THE_TABLE, *AT_THE_SOFA)

    assert grade(report_of(REMOTE), "RemoteControl", HOUSE, looked_from) is Outcome.SUCCESS


def test_a_report_at_a_target_that_is_shut_in_is_a_false_find() -> None:
    report = report_of(EGG_IN_THE_FRIDGE)

    assert grade(report, "Egg", HOUSE, AT_THE_FRIDGE) is Outcome.FALSE_FIND


def test_each_target_of_the_kind_counts_as_a_success() -> None:
    second_remote = Item(
        "RemoteControl|2", "RemoteControl", Point2D(2.2, 3.4), 0.85, "kitchen", "DiningTable|1"
    )
    house = home(second_remote)
    at_the_second = report_of(second_remote)

    assert grade(report_of(REMOTE), "RemoteControl", house, AT_THE_SOFA) is Outcome.SUCCESS
    assert grade(at_the_second, "RemoteControl", house, AT_THE_TABLE) is Outcome.SUCCESS
    assert grade(at_the_second, "RemoteControl", house, AT_THE_SOFA) is Outcome.FALSE_FIND


def test_a_target_of_the_kind_on_the_floor_counts_when_a_look_across_its_room_saw_it() -> None:
    television = Item("Television|1", "Television", Point2D(7.5, 0.5), 0.5, "living")
    across_the_room = (Point2D(4.625, 3.625),)

    assert across_the_room[0].distance_to(television.position) > 1.5
    assert grade(report_of(television), "Television", home(television), across_the_room) is (
        Outcome.SUCCESS
    )


def test_nearest_room_first_searches_its_own_room_before_the_next_room() -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)

    report = nearest_room_first(world, KNOWN_MAP, "Mug", random.Random(1))

    assert report == report_of(MUG)
    assert len(world.look_steps) == 2
    assert world.trail[world.look_steps[0]] == Point2D(0.375, 0.375)


def test_nearest_room_first_goes_to_the_nearest_furniture_of_the_next_room() -> None:
    world = HouseWorld(HOUSE, IN_LIVING_ROOM)

    report = nearest_room_first(world, KNOWN_MAP, "Mug", random.Random(1))

    assert report == report_of(MUG)
    assert len(world.look_steps) == 2


def test_random_room_order_takes_the_room_order_from_the_seed() -> None:
    kitchen_first = HouseWorld(HOUSE, KITCHEN_CORNER)
    living_room_first = HouseWorld(HOUSE, KITCHEN_CORNER)

    first_report = random_room_order(
        kitchen_first, KNOWN_MAP, "RemoteControl", random.Random(seed_with_first_room("kitchen"))
    )
    second_report = random_room_order(
        living_room_first,
        KNOWN_MAP,
        "RemoteControl",
        random.Random(seed_with_first_room("living")),
    )

    assert first_report == second_report == report_of(REMOTE)
    assert len(kitchen_first.look_steps) == REACHABLE_FURNITURE
    assert len(living_room_first.look_steps) == 1
    assert living_room_first.distance_driven < kitchen_first.distance_driven


@pytest.mark.parametrize("search", [random_room_order, nearest_room_first])
def test_a_baseline_looks_at_each_furniture_that_it_can_reach_and_then_gives_up(
    search: Searcher,
) -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)

    report = search(world, KNOWN_MAP, "Statue", random.Random(1))

    assert report == Report(found=None)
    assert len(world.look_steps) == REACHABLE_FURNITURE


def test_with_rooms_only_a_baseline_looks_at_the_room_point_then_at_the_furniture_it_saw() -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)

    report = nearest_room_first(world, ROOMS_MAP, "Mug", random.Random(1))

    looked_from = [world.trail[step] for step in world.look_steps]
    assert report == report_of(MUG)
    assert len(looked_from) == 2
    assert looked_from[0].distance_to(KITCHEN.inside_point()) < 0.25
    assert looked_from[0].distance_to(MUG.position) > 1.5
    assert looked_from[1] == AT_THE_TABLE[0]


def test_with_rooms_only_random_room_order_takes_the_room_order_from_the_seed() -> None:
    kitchen_first = HouseWorld(HOUSE, KITCHEN_CORNER)
    living_room_first = HouseWorld(HOUSE, KITCHEN_CORNER)

    first_report = random_room_order(
        kitchen_first, ROOMS_MAP, "RemoteControl", random.Random(seed_with_first_room("kitchen"))
    )
    second_report = random_room_order(
        living_room_first,
        ROOMS_MAP,
        "RemoteControl",
        random.Random(seed_with_first_room("living")),
    )

    assert first_report == second_report == report_of(REMOTE)
    assert len(kitchen_first.look_steps) == 5
    assert len(living_room_first.look_steps) == 2


@pytest.mark.parametrize("search", [random_room_order, nearest_room_first])
def test_with_rooms_only_a_baseline_skips_a_thing_on_the_floor_that_is_not_furniture(
    search: Searcher,
) -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)

    report = search(world, ROOMS_MAP, "Statue", random.Random(1))

    reachable_rooms = 2
    assert report == Report(found=None)
    assert len(world.look_steps) == reachable_rooms + REACHABLE_FURNITURE
    assert all(point.distance_to(FLOOR_LAMP.position) > 0.5 for point in world.trail)


def test_the_perfect_searcher_drives_the_shortest_path_and_looks_one_time() -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)
    viewpoint = nearest_viewpoint(HOUSE, GRID, KITCHEN_CORNER, "RemoteControl")

    report = perfect(world, FULL_MAP, "RemoteControl", random.Random(1))

    assert viewpoint is not None
    assert report == report_of(REMOTE)
    assert world.distance_driven == pytest.approx(viewpoint.path_m)
    assert len(world.look_steps) == 1


def test_the_perfect_searcher_gives_up_when_no_look_can_return_the_target() -> None:
    world = HouseWorld(HOUSE, KITCHEN_CORNER)

    assert perfect(world, FULL_MAP, "Egg", random.Random(1)) == Report(found=None)
    assert world.distance_driven == 0.0


def test_run_task_gives_one_graded_trial_for_each_entrant() -> None:
    search_task = task(KITCHEN_CORNER, "RemoteControl")
    viewpoint = nearest_viewpoint(HOUSE, GRID, KITCHEN_CORNER, "RemoteControl")

    trials = run_task(search_task, HOUSE, BASELINES)

    assert viewpoint is not None
    assert [trial.searcher for trial in trials] == [entrant.name for entrant in BASELINES]
    for trial in trials:
        assert trial.task == search_task
        assert trial.outcome is Outcome.SUCCESS
        assert trial.shortest_path_m == pytest.approx(viewpoint.path_m)
        assert trial.sim_time_s == pytest.approx(
            trial.path_m / SPEED_MPS + trial.looks * LOOK_SECONDS
        )
        assert trial.trail[0] == KITCHEN_CORNER_CELL_CENTRE
        assert trial.look_steps[-1] == len(trial.trail) - 1
        assert len(trial.look_steps) == trial.looks
    perfect_trial = trials[-1]
    assert perfect_trial.path_m == pytest.approx(viewpoint.path_m)
    assert perfect_trial.spl == pytest.approx(1.0)
    assert perfect_trial.looks == 1


@pytest.mark.parametrize(
    ("start", "target_kind"),
    [(KITCHEN_CORNER, "Egg"), (KITCHEN_CORNER, "Sofa"), (IN_VIEW_OF_THE_MUG, "Mug")],
)
def test_run_task_rejects_a_task_that_is_not_valid(start: Point2D, target_kind: str) -> None:
    with pytest.raises(ValueError, match=f"got a {target_kind} in house 0"):
        run_task(task(start, target_kind), HOUSE, BASELINES)


def test_only_the_perfect_searcher_among_the_baselines_knows_every_item() -> None:
    assert [(entrant.name, entrant.knows_every_item) for entrant in BASELINES] == [
        ("random room order", False),
        ("nearest room first", False),
        ("perfect searcher", True),
    ]


def test_a_searcher_gets_the_known_map_and_only_a_perfect_one_gets_each_item() -> None:
    maps: list[HomeMap] = []

    def record_the_map(_car: Car, home_map: HomeMap, _kind: str, _rng: random.Random) -> Report:
        maps.append(home_map)
        return Report(found=None)

    run_task(
        task(KITCHEN_CORNER, "RemoteControl"),
        HOUSE,
        (
            Entrant("a searcher", record_the_map),
            Entrant("a perfect searcher", record_the_map, knows_every_item=True),
        ),
    )

    assert maps[0].house.items == (TABLE, FRIDGE, SOFA, BED)
    assert maps[1].house.items == ITEMS


def test_in_the_rooms_condition_a_searcher_gets_no_items_and_a_perfect_one_gets_each_item() -> None:
    maps: list[HomeMap] = []

    def record_the_map(_car: Car, home_map: HomeMap, _kind: str, _rng: random.Random) -> Report:
        maps.append(home_map)
        return Report(found=None)

    run_tasks(
        [task(KITCHEN_CORNER, "RemoteControl")],
        [HOUSE],
        (
            Entrant("a searcher", record_the_map),
            Entrant("a perfect searcher", record_the_map, knows_every_item=True),
        ),
        condition=Condition.ROOMS,
    )

    assert maps[0].house == House(HOUSE.rooms, HOUSE.openings, ())
    assert maps[1].house.items == ITEMS


def test_a_searcher_gets_its_own_random_numbers_from_the_seed_of_the_task() -> None:
    drawn: list[float] = []

    def draw_a_number(_car: Car, _home: HomeMap, _kind: str, rng: random.Random) -> Report:
        drawn.append(rng.random())
        return Report(found=None)

    trials = run_task(
        task(KITCHEN_CORNER, "RemoteControl", seed=42), HOUSE, (Entrant("draw", draw_a_number),)
    )

    search_task = task(KITCHEN_CORNER, "RemoteControl", seed=42)
    assert drawn == [searcher_rng(search_task).random()]
    assert drawn != [random.Random(42).random()]
    assert drawn != [searcher_rng(task(KITCHEN_CORNER, "RemoteControl", seed=43)).random()]
    assert trials[0].outcome is Outcome.NOT_FOUND
    assert trials[0].spl == 0.0


def test_a_wrong_report_or_a_guess_is_a_false_find_with_no_credit() -> None:
    def point_at_the_mug(_car: Car, _home: HomeMap, _kind: str, _rng: random.Random) -> Report:
        return report_of(MUG)

    def guess_the_sofa(_car: Car, home_map: HomeMap, _kind: str, _rng: random.Random) -> Report:
        sofa = next(place for place in home_map.house.items if place.kind == "Sofa")
        return Report(Detection(sofa.kind, sofa.position))

    trials = run_task(
        task(KITCHEN_CORNER, "RemoteControl"),
        HOUSE,
        (Entrant("wrong", point_at_the_mug), Entrant("guess", guess_the_sofa)),
    )

    assert SOFA.position.distance_to(REMOTE.position) <= FOUND_TOLERANCE
    assert [trial.outcome for trial in trials] == [Outcome.FALSE_FIND, Outcome.FALSE_FIND]
    assert [trial.spl for trial in trials] == [0.0, 0.0]


def test_run_tasks_takes_the_house_of_each_task_by_its_index() -> None:
    furniture_only = House(HOUSE.rooms, HOUSE.openings, (TABLE, SOFA))
    in_the_second_house = SearchTask(1, KITCHEN_CORNER, "RemoteControl", TaskKind.FIND_ONE, seed=1)

    trials = run_tasks([in_the_second_house], (furniture_only, HOUSE), BASELINES)

    assert len(trials) == len(BASELINES)
    assert all(trial.outcome is Outcome.SUCCESS for trial in trials)


def trial(searcher: str, outcome: Outcome, path_m: float, looks: int, seed: int = 1) -> Trial:
    return Trial(
        task=task(KITCHEN_CORNER, "RemoteControl", seed),
        searcher=searcher,
        repeat=0,
        outcome=outcome,
        shortest_path_m=2.0,
        path_m=path_m,
        sim_time_s=path_m / SPEED_MPS,
        looks=looks,
        trail=(KITCHEN_CORNER_CELL_CENTRE,),
        look_steps=(),
    )


def test_spl_is_the_shortest_path_divided_by_the_driven_path_on_a_success() -> None:
    assert trial("a", Outcome.SUCCESS, path_m=8.0, looks=1).spl == pytest.approx(0.25)
    assert trial("a", Outcome.SUCCESS, path_m=2.0, looks=1).spl == pytest.approx(1.0)
    assert trial("a", Outcome.NOT_FOUND, path_m=8.0, looks=1).spl == 0.0
    assert trial("a", Outcome.FALSE_FIND, path_m=2.0, looks=1).spl == 0.0


def test_summarise_gives_the_rates_and_the_means_for_each_searcher_in_order() -> None:
    trials = (
        trial("slow", Outcome.SUCCESS, path_m=4.0, looks=3),
        trial("fast", Outcome.SUCCESS, path_m=2.0, looks=1),
        trial("slow", Outcome.FALSE_FIND, path_m=6.0, looks=1),
        trial("slow", Outcome.NOT_FOUND, path_m=8.0, looks=5),
        trial("slow", Outcome.SUCCESS, path_m=2.0, looks=3),
    )

    slow, fast = summarise(trials)

    assert (slow.searcher, slow.trials) == ("slow", 4)
    assert slow.success_rate == pytest.approx(0.5)
    assert slow.spl == pytest.approx((0.5 + 0.0 + 0.0 + 1.0) / 4)
    assert slow.false_find_rate == pytest.approx(0.25)
    assert slow.mean_path_m == pytest.approx(5.0)
    assert slow.mean_sim_time_s == pytest.approx(5.0 / SPEED_MPS)
    assert slow.mean_looks == pytest.approx(3.0)
    assert (fast.searcher, fast.trials, fast.spl) == ("fast", 1, pytest.approx(1.0))


def test_pass_k_is_the_share_of_tasks_where_each_trial_of_a_searcher_succeeds() -> None:
    task_a = [Outcome.SUCCESS, Outcome.SUCCESS, Outcome.FALSE_FIND]
    task_b = [Outcome.SUCCESS, Outcome.SUCCESS, Outcome.SUCCESS]
    trials = [
        trial("a", outcome, path_m=2.0, looks=1, seed=seed)
        for seed, outcomes in ((1, task_a), (2, task_b))
        for outcome in outcomes
    ]

    (summary,) = summarise(trials)

    assert summary.trials == 6
    assert summary.pass_k == pytest.approx(0.5)
    assert summary.success_rate == pytest.approx(5 / 6)


def test_run_task_repeats_each_entrant_and_the_first_repeat_is_the_single_trial() -> None:
    search_task = task(KITCHEN_CORNER, "RemoteControl")

    single = run_task(search_task, HOUSE, BASELINES)
    repeated = run_task(search_task, HOUSE, BASELINES, trials=3)

    assert [(trial.searcher, trial.repeat) for trial in repeated] == [
        (entrant.name, repeat) for entrant in BASELINES for repeat in range(3)
    ]
    assert [trial for trial in repeated if trial.repeat == 0] == list(single)


def test_each_repeat_draws_new_numbers_from_the_random_numbers_of_the_task() -> None:
    drawn: list[float] = []

    def draw_a_number(_car: Car, _home: HomeMap, _kind: str, rng: random.Random) -> Report:
        drawn.append(rng.random())
        return Report(found=None)

    search_task = task(KITCHEN_CORNER, "RemoteControl", seed=42)

    run_task(search_task, HOUSE, (Entrant("draw", draw_a_number),), trials=3)

    assert len(set(drawn)) == 3
    assert drawn[0] == searcher_rng(search_task).random()


def test_run_tasks_gives_the_trials_of_each_task_to_each_entrant() -> None:
    tasks = [task(KITCHEN_CORNER, "RemoteControl", seed) for seed in (1, 2)]

    trials = run_tasks(tasks, (HOUSE,), BASELINES, trials=2)

    assert len(trials) == 2 * len(BASELINES) * 2


def test_run_tasks_stops_before_the_next_task_when_stop_before_says_so() -> None:
    tasks = [task(KITCHEN_CORNER, "RemoteControl", seed) for seed in (1, 2, 3)]
    seen: list[int] = []

    def after_two_tasks(so_far: Sequence[Trial]) -> bool:
        seen.append(len(so_far))
        return len(so_far) >= 2 * len(BASELINES)

    trials = run_tasks(tasks, (HOUSE,), BASELINES, stop_before=after_two_tasks)

    assert [trial.task.seed for trial in trials] == [1] * len(BASELINES) + [2] * len(BASELINES)
    assert seen == [len(BASELINES), 2 * len(BASELINES)]
