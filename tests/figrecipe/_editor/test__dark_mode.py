#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for figrecipe._editor._dark_mode."""

from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from figrecipe._editor._dark_mode import apply_dark_mode


def test_apply_dark_mode_recolors_a_left_title():
    """A loc='left' title is a separate artist; dark mode must reach it too."""
    # Arrange
    figure = Figure()
    axes = figure.subplots()
    axes.set_title("left", loc="left")
    # Act
    apply_dark_mode(figure)
    # Assert
    assert to_hex(axes._left_title.get_color()) == "#e8e8e8"
