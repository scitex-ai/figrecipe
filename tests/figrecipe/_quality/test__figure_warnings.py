"""The ``warnings`` a finished figure carries."""

import matplotlib.pyplot as plt
import pytest

from figrecipe._quality._figure_warnings import figure_warnings


def codes(ax):
    return [w["code"] for w in figure_warnings(ax.figure)]


def test_bars_from_zero_give_no_warning():
    # Arrange
    _, ax = plt.subplots()
    # Act
    ax.bar([0, 1], [2, 3])
    # Assert
    assert codes(ax) == []


@pytest.mark.parametrize(
    "method, limit, text",
    [
        ("bar", "set_ylim", "The y axis starts at 1.5, not 0:"),
        ("barh", "set_xlim", "The x axis starts at 1.5, not 0:"),
    ],
)
def test_a_cut_base_is_named(method, limit, text):
    # Arrange
    _, ax = plt.subplots()
    getattr(ax, method)([0, 1], [2, 3])
    # Act
    getattr(ax, limit)(1.5, 4)
    # Assert
    assert figure_warnings(ax.figure)[0]["message"].startswith(text)


def test_negative_bars_cut_at_the_top_are_named():
    # Arrange
    _, ax = plt.subplots()
    ax.bar([0, 1], [-2, -3])
    # Act
    ax.set_ylim(-4, -1)
    # Assert
    assert "ends at -1.0, not 0" in figure_warnings(ax.figure)[0]["message"]


def test_floating_bars_inside_the_view_give_no_warning():
    # Arrange
    _, ax = plt.subplots()
    ax.barh([0, 1], [2, 1], left=[2020, 2022])
    # Act
    ax.set_xlim(2019, 2024)
    # Assert
    assert codes(ax) == []


def test_a_logarithmic_axis_gives_no_warning():
    # Arrange
    _, ax = plt.subplots()
    ax.bar([0, 1], [10, 100])
    # Act
    ax.set_yscale("log")
    # Assert
    assert codes(ax) == []


def test_the_codes_are_the_documented_ones():
    # Arrange
    from figrecipe._quality._figure_warnings import CODES

    # Act
    # Assert -- other programs branch on these; never rename one.
    assert CODES == (
        "marks_outside_axes",
        "tick_labels_overlap",
        "bar_axis_not_zero",
        "missing_glyphs",
    )
