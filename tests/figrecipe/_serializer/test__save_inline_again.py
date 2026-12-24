"""A figure whose recipe carries its own data can be changed and saved again."""

import matplotlib

matplotlib.use("Agg")

from types import SimpleNamespace

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._django.handlers.core import _persist_recipe_snapshot


@pytest.fixture(params=["barh", "plot"])
def recipe(request, tmp_path):
    fig, ax = fr.subplots()
    getattr(ax, request.param)(np.arange(3), np.array([4, 0, 7]), id="counted")
    fr.save(
        fig, tmp_path / "chart.png", data_format="inline", validate=False, verbose=False
    )
    return tmp_path / "chart.yaml"


@pytest.fixture
def changed(recipe):
    fig, ax = fr.reproduce(recipe)
    ax.set_title("Changed")
    fig.save_recipe(recipe)
    return recipe


def _drawn(recipe):
    fig, _ = fr.reproduce(recipe)
    ax = fig.get_axes()[0]
    if ax.patches:
        return [bar.get_width() for bar in ax.patches]
    return list(ax.lines[0].get_ydata())


def test_a_change_is_in_the_file(changed):
    # Arrange
    fig, _ = fr.reproduce(changed)
    # Act
    title = fig.get_axes()[0].get_title()
    # Assert
    assert title == "Changed"


def test_the_data_is_unchanged(changed):
    # Arrange
    recipe = changed
    # Act
    values = _drawn(recipe)
    # Assert
    assert values == [4, 0, 7]


def test_the_recipe_stays_one_file(changed):
    # Arrange
    folder = changed.with_name("chart_data")
    # Act
    left = folder.exists()
    # Assert
    assert left is False


def test_a_second_change_is_saved_as_well(changed):
    # Arrange
    fig, ax = fr.reproduce(changed)
    ax.set_xlabel("Second")
    # Act
    fig.save_recipe(changed)
    # Assert
    assert fr.reproduce(changed)[0].get_axes()[0].get_xlabel() == "Second"


def test_the_editor_reports_the_change_as_saved(recipe):
    # Arrange
    fig, ax = fr.reproduce(recipe)
    ax.set_title("From the editor")
    editor = SimpleNamespace(fig=fig, recipe_path=recipe)
    # Act
    saved = _persist_recipe_snapshot(editor)
    # Assert
    assert saved is True


def test_all_data_in_one_table_can_still_be_asked_for(recipe):
    # Arrange
    fig, _ = fr.reproduce(recipe)
    # Act
    fig.save_recipe(recipe, csv_format="single")
    # Assert
    assert _drawn(recipe) == [4, 0, 7]
