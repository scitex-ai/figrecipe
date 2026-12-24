"""Random numbers of a call are kept without touching those of the script."""

import numpy as np
import pytest

from figrecipe._utils._random_state import drawn_from, parse_state, state_if_used


@pytest.fixture(autouse=True)
def _numbers_of_the_other_tests():
    before = np.random.get_state()
    yield
    np.random.set_state(before)


def test_a_recorded_state_gives_the_same_numbers():
    # Arrange
    before = np.random.get_state()
    first = np.random.uniform(size=5).tolist()
    text = state_if_used(before)
    # Act
    with drawn_from(text):
        again = np.random.uniform(size=5).tolist()
    # Assert
    assert again == first


def test_drawing_again_leaves_the_numbers_of_the_script():
    # Arrange
    text = state_if_used(np.random.get_state()) or None
    np.random.seed(3)
    expected = np.random.uniform()
    np.random.seed(3)
    # Act
    with drawn_from(text):
        np.random.uniform(size=9)
    # Assert
    assert np.random.uniform() == expected


def test_a_call_without_random_numbers_records_none():
    # Arrange
    before = np.random.get_state()
    # Act
    text = state_if_used(before)
    # Assert
    assert text is None


@pytest.mark.parametrize("text", ["", "PCG64:1:0:0.0:AAAA", "MT19937:1:0:0.0:AAAA"])
def test_a_damaged_state_is_refused(text):
    # Arrange
    refused = pytest.raises(ValueError)
    # Act
    # Assert
    with refused:
        parse_state(text)
