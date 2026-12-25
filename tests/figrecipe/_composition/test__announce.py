#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""0.57.1 names the options of a grid whose meaning changes in 0.59.0."""

import warnings

import pytest

import figrecipe as fr


@pytest.fixture
def panels(tmp_path):
    out = {}
    for col in (0, 1):
        fig, ax = fr.subplots()
        ax.plot([0, 1], [0, col + 1])
        path = tmp_path / f"p{col}.yaml"
        fr.save(fig, path, validate=False, verbose=False)
        out[(0, col)] = path
    return out


def _announced(panels, **options):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        fr.compose(layout=(1, 2), sources=panels, **options)
    return [str(w.message) for w in seen if issubclass(w.category, FutureWarning)]


@pytest.mark.parametrize(
    "options",
    [
        {"space_w_mm": 9},
        {"margin_left_mm": 9},
        {"constrained_layout": False},
        {"canvas_size_mm": (180, 60)},
        {"width_mm": 180},
        {"gap_mm": 7},
    ],
    ids=lambda options: next(iter(options)),
)
def test_a_changing_option_names_the_version(panels, options):
    # Arrange
    name = next(iter(options))
    # Act
    messages = _announced(panels, **options)
    # Assert
    assert [name in m and "0.59.0" in m for m in messages] == [True]


@pytest.mark.parametrize("options", [{}, {"axes_width_mm": 30}, {"gap_mm": 2.0}], ids=str)
def test_other_options_are_quiet(panels, options):
    # Arrange
    # Act
    messages = _announced(panels, **options)
    # Assert
    assert messages == []


# EOF
