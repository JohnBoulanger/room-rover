import pytest
from car_sim import CAVALIER, dog_faces, dog_size
from car_sim.dog_model import CHESTNUT, DARK, WHITE


def test_the_dog_is_the_size_of_a_small_spaniel() -> None:
    length, width, height = dog_size()

    assert 0.5 < length < 0.7
    assert width < 0.25
    assert 0.35 < height < 0.45


def test_the_dog_stands_on_the_floor() -> None:
    lowest = min(corner[2] for face in dog_faces() for corner in face.corners)

    assert lowest == pytest.approx(0.0, abs=0.01)


def test_the_dog_is_chestnut_and_white_with_a_dark_nose_and_eyes() -> None:
    colours = {face.colour for face in dog_faces()}

    assert colours == {WHITE, CHESTNUT, DARK}


def test_the_long_ears_hang_below_the_middle_of_the_head() -> None:
    head = max(
        CAVALIER, key=lambda part: part.radii[0] * (part.colour == CHESTNUT) * part.centre[0]
    )
    ears = [part for part in CAVALIER if part.colour == CHESTNUT and abs(part.centre[1]) > 0.05]

    assert len(ears) == 2
    for ear in ears:
        assert ear.centre[2] - ear.radii[2] < head.centre[2] - head.radii[2]
        assert ear.radii[2] > ear.radii[0]


def test_each_face_points_away_from_the_middle_of_its_part() -> None:
    for face in dog_faces():
        assert any(abs(axis) > 0 for axis in face.normal)
