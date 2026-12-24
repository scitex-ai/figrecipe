#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for figrecipe._utils._axes_titles."""

from matplotlib.figure import Figure

from figrecipe._utils._axes_titles import axes_title_texts


def test_axes_title_texts_includes_the_left_title_artist():
    # Arrange
    axes = Figure().subplots()
    axes.set_title("left", loc="left")
    # Act
    texts = axes_title_texts(axes)
    # Assert
    assert any(t.get_text() == "left" for t in texts)


def test_axes_title_texts_returns_three_distinct_artists():
    # Arrange
    axes = Figure().subplots()
    # Act
    texts = axes_title_texts(axes)
    # Assert
    assert len({id(t) for t in texts}) == 3
