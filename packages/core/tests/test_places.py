import pytest
from car_core import Place, PlaceRegistry, Pose2D, UnknownPlaceError

KITCHEN = Place("Kitchen", Pose2D(4.0, 0.0))
BEDROOM = Place("bedroom", Pose2D(0.0, 3.0))


def test_get_finds_a_place_by_its_normalised_name() -> None:
    registry = PlaceRegistry([KITCHEN, BEDROOM])
    assert registry.get("  KITCHEN ") == KITCHEN
    assert registry.get("Bedroom") == BEDROOM


def test_get_raises_for_an_unknown_name() -> None:
    registry = PlaceRegistry([KITCHEN])
    with pytest.raises(UnknownPlaceError):
        registry.get("garage")


def test_unknown_place_error_is_a_lookup_error() -> None:
    assert issubclass(UnknownPlaceError, LookupError)


def test_names_are_normalised_and_sorted() -> None:
    registry = PlaceRegistry([KITCHEN, BEDROOM, Place(" Living Room ", Pose2D(1.0, 1.0))])
    assert registry.names() == ("bedroom", "kitchen", "living room")


def test_names_is_empty_for_an_empty_registry() -> None:
    assert PlaceRegistry([]).names() == ()


@pytest.mark.parametrize("name", ["", "   "])
def test_an_empty_name_is_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="empty"):
        PlaceRegistry([Place(name, Pose2D(0.0, 0.0))])


def test_two_places_with_the_same_normalised_name_are_rejected() -> None:
    with pytest.raises(ValueError, match="same name"):
        PlaceRegistry([KITCHEN, Place(" kitchen", Pose2D(9.0, 9.0))])


def test_nearest_returns_the_closest_place_and_its_distance() -> None:
    registry = PlaceRegistry([KITCHEN, BEDROOM])
    result = registry.nearest(Pose2D(0.0, 2.0))
    assert result is not None
    place, distance = result
    assert place == BEDROOM
    assert distance == pytest.approx(1.0)


def test_nearest_is_none_for_an_empty_registry() -> None:
    assert PlaceRegistry([]).nearest(Pose2D(0.0, 0.0)) is None


def test_registry_accepts_any_iterable() -> None:
    registry = PlaceRegistry(place for place in [KITCHEN, BEDROOM])
    assert registry.names() == ("bedroom", "kitchen")
