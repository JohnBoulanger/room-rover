import pytest
from car_core import House, Item, Opening, Point2D, Room, step_crosses_segment

KITCHEN = Room(
    "room|1",
    "Kitchen",
    (Point2D(0.0, 0.0), Point2D(4.0, 0.0), Point2D(4.0, 4.0), Point2D(0.0, 4.0)),
)
L_SHAPED_LIVING_ROOM = Room(
    "room|2",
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
DOOR = Opening("room|1", "room|2", Point2D(4.0, 0.5), Point2D(4.0, 1.5))


def test_point_distance_is_a_straight_line_in_metres() -> None:
    assert Point2D(1.0, 1.0).distance_to(Point2D(4.0, 5.0)) == pytest.approx(5.0)


@pytest.mark.parametrize("point", [Point2D(0.1, 0.1), Point2D(2.0, 2.0), Point2D(3.9, 3.9)])
def test_a_room_contains_the_points_inside_its_outline(point: Point2D) -> None:
    assert KITCHEN.contains(point)


@pytest.mark.parametrize("point", [Point2D(-0.1, 2.0), Point2D(4.1, 2.0), Point2D(2.0, 4.1)])
def test_a_room_does_not_contain_the_points_outside_its_outline(point: Point2D) -> None:
    assert not KITCHEN.contains(point)


def test_the_inside_point_of_a_room_is_its_centroid_when_the_centroid_is_inside() -> None:
    assert KITCHEN.inside_point() == Point2D(2.0, 2.0)
    centroid = L_SHAPED_LIVING_ROOM.inside_point()
    assert (centroid.x, centroid.y) == (pytest.approx(19 / 3), pytest.approx(5 / 3))


def test_the_inside_point_of_a_thin_l_shaped_room_is_inside_when_the_centroid_is_not() -> None:
    thin_l = Room(
        "room|3",
        "Hallway",
        (
            Point2D(0.0, 0.0),
            Point2D(4.0, 0.0),
            Point2D(4.0, 1.0),
            Point2D(1.0, 1.0),
            Point2D(1.0, 4.0),
            Point2D(0.0, 4.0),
        ),
    )
    centroid_y = 9.5 / 7

    assert not thin_l.contains(Point2D(centroid_y, centroid_y))
    point = thin_l.inside_point()
    assert (point.x, point.y) == (pytest.approx(0.5), pytest.approx(centroid_y))
    assert thin_l.contains(point)


def test_an_l_shaped_room_does_not_contain_its_notch() -> None:
    assert L_SHAPED_LIVING_ROOM.contains(Point2D(5.0, 1.0))
    assert L_SHAPED_LIVING_ROOM.contains(Point2D(7.0, 3.0))
    assert not L_SHAPED_LIVING_ROOM.contains(Point2D(5.0, 3.0))


def test_a_point_on_a_shared_wall_is_in_exactly_one_of_the_two_rooms() -> None:
    on_the_shared_wall = Point2D(4.0, 1.0)

    assert not KITCHEN.contains(on_the_shared_wall)
    assert L_SHAPED_LIVING_ROOM.contains(on_the_shared_wall)


def test_an_opening_joins_its_two_rooms_in_either_order() -> None:
    assert DOOR.joins("room|1", "room|2")
    assert DOOR.joins("room|2", "room|1")
    assert not DOOR.joins("room|1", "room|3")


def test_a_house_finds_the_room_at_a_point() -> None:
    house = House(rooms=(KITCHEN, L_SHAPED_LIVING_ROOM), openings=(DOOR,), items=())
    assert house.room_at(Point2D(1.0, 1.0)) == KITCHEN
    assert house.room_at(Point2D(7.0, 3.0)) == L_SHAPED_LIVING_ROOM
    assert house.room_at(Point2D(5.0, 3.0)) is None


def test_a_house_has_an_opening_across_a_step_only_through_the_hole_of_those_two_rooms() -> None:
    house = House(rooms=(KITCHEN, L_SHAPED_LIVING_ROOM), openings=(DOOR,), items=())
    through_the_door = (Point2D(3.9, 1.0), Point2D(4.1, 1.0))
    through_the_wall = (Point2D(3.9, 3.0), Point2D(4.1, 3.0))

    assert house.has_opening_across("room|1", "room|2", *through_the_door)
    assert house.has_opening_across("room|2", "room|1", *through_the_door)
    assert not house.has_opening_across("room|1", "room|2", *through_the_wall)
    assert not house.has_opening_across("room|1", "room|3", *through_the_door)


def test_an_item_is_on_the_floor_unless_something_holds_it() -> None:
    sofa = Item("Sofa|2|0", "Sofa", Point2D(7.0, 1.0), 0.4, "room|2")
    remote = Item(
        "RemoteControl|2|1", "RemoteControl", Point2D(7.1, 1.0), 0.8, "room|2", "Sofa|2|0"
    )
    assert sofa.holder_id is None
    assert remote.holder_id == sofa.id


@pytest.mark.parametrize(
    ("step_start", "step_end", "crosses"),
    [
        (Point2D(3.9, 1.0), Point2D(4.1, 1.0), True),
        (Point2D(4.1, 1.0), Point2D(3.9, 1.0), True),
        (Point2D(3.9, 1.5), Point2D(4.1, 1.5), True),
        (Point2D(3.9, 3.0), Point2D(4.1, 3.0), False),
        (Point2D(3.5, 1.0), Point2D(3.9, 1.0), False),
        (Point2D(3.9, 1.0), Point2D(3.9, 1.2), False),
        (Point2D(4.0, 1.0), Point2D(4.1, 1.0), True),
        (Point2D(3.9, 1.0), Point2D(4.0, 1.0), True),
        (Point2D(4.0, 1.0), Point2D(4.0, 1.2), False),
    ],
)
def test_a_step_crosses_a_segment_only_when_it_passes_through_it(
    step_start: Point2D, step_end: Point2D, *, crosses: bool
) -> None:
    assert step_crosses_segment(step_start, step_end, DOOR.start, DOOR.end) is crosses


def test_a_room_with_no_outline_contains_no_point() -> None:
    assert not Room("empty", "Kitchen", ()).contains(Point2D(0.0, 0.0))
