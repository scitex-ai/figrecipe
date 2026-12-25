#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""distribute_panels(direction="vertical", spacing_mm=...) keeps the row order.

Every position is read back from the figure.
"""

import matplotlib

matplotlib.use("Agg")

import pytest

import figrecipe as fr

ROWS = [(0, 0), (1, 0), (2, 0)]
MM_PER_INCH = 25.4


def _three_rows():
    """Return a figure of three rows and its three matplotlib axes, top first."""
    fig, axes = fr.subplots(3, 1)
    for i in range(3):
        axes[i].plot([1, 2], [i, i + 1])
    return fig, [getattr(axes[i], "_ax", axes[i]) for i in range(3)]


def _bottoms(mpl_axes):
    """Return the lower edge of every row in figure fractions, top row first."""
    return [ax.get_position().y0 for ax in mpl_axes]


class TestDistributeVerticalSpacing:
    """Rows keep their order and get the asked gap."""

    def test_rows_stay_top_to_bottom_with_fixed_spacing(self):
        """Row 0 stays above row 1, and row 1 above row 2."""
        # Arrange
        fig, mpl_axes = _three_rows()

        # Act
        fr.distribute_panels(fig, ROWS, direction="vertical", spacing_mm=5)

        # Assert
        bottoms = _bottoms(mpl_axes)
        assert bottoms == sorted(bottoms, reverse=True)

    def test_gap_between_rows_is_the_asked_spacing(self):
        """The space between row 0 and row 1 is 5 mm."""
        # Arrange
        fig, mpl_axes = _three_rows()

        # Act
        fr.distribute_panels(fig, ROWS, direction="vertical", spacing_mm=5)

        # Assert
        upper, lower = mpl_axes[0].get_position(), mpl_axes[1].get_position()
        gap_mm = (upper.y0 - lower.y1) * fig.fig.get_figheight() * MM_PER_INCH
        assert gap_mm == pytest.approx(5.0)

    def test_no_row_leaves_the_figure_with_fixed_spacing(self):
        """No row is moved above the upper edge of the figure."""
        # Arrange
        fig, mpl_axes = _three_rows()

        # Act
        fr.distribute_panels(fig, ROWS, direction="vertical", spacing_mm=5)

        # Assert
        assert max(ax.get_position().y1 for ax in mpl_axes) <= 1.0

    def test_even_distribution_leaves_even_rows_in_place(self):
        """Without spacing_mm, rows that are already even do not move."""
        # Arrange
        fig, mpl_axes = _three_rows()
        before = _bottoms(mpl_axes)

        # Act
        fr.distribute_panels(fig, ROWS, direction="vertical")

        # Assert
        assert _bottoms(mpl_axes) == pytest.approx(before)
