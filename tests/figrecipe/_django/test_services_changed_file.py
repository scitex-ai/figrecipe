"""An open editor notices when its recipe was written by somebody else."""

import logging

import matplotlib

matplotlib.use("Agg")

import pytest

pytest.importorskip("django")

import figrecipe as fr
from figrecipe._django import services
from figrecipe._django.handlers.core import _persist_recipe_snapshot


def _write(path, title):
    fig, ax = fr.subplots()
    ax.plot([1, 2, 3], [4, 0, 7], id="line")
    ax.set_title(title)
    fr.save(fig, path.with_suffix(".png"), validate=False, verbose=False)


def _title(editor):
    return editor.fig.get_axes()[0].get_title()


@pytest.fixture
def recipe(tmp_path):
    path = tmp_path / "chart.yaml"
    _write(path, "first")
    yield path
    for key in ("one", "two"):
        services.remove_editor(key)


def test_an_unchanged_file_keeps_the_open_editor(recipe):
    # Arrange
    opened = services.get_or_create_editor("one", str(recipe))
    # Act
    again = services.get_or_create_editor("one", str(recipe))
    # Assert
    assert again is opened


def test_a_file_written_by_others_is_read_anew(recipe):
    # Arrange
    services.get_or_create_editor("one", str(recipe))
    _write(recipe, "by the AI")
    # Act
    editor = services.get_or_create_editor("one", str(recipe))
    # Assert
    assert _title(editor) == "by the AI"


def test_its_own_saving_keeps_the_open_editor(recipe):
    # Arrange
    opened = services.get_or_create_editor("one", str(recipe))
    opened.fig.get_axes()[0].set_title("mine")
    _persist_recipe_snapshot(opened)
    # Act
    again = services.get_or_create_editor("one", str(recipe))
    # Assert
    assert again is opened


def test_a_second_session_sees_what_the_first_one_saved(recipe):
    # Arrange
    services.get_or_create_editor("two", str(recipe))
    first = services.get_or_create_editor("one", str(recipe))
    fig, ax = fr.reproduce(recipe)
    ax.set_title("by the first")
    first.fig = fig
    _persist_recipe_snapshot(first)
    # Act
    second = services.get_or_create_editor("two", str(recipe))
    # Assert
    assert _title(second) == "by the first"


def test_a_deleted_file_leaves_the_open_editor_alone(recipe):
    # Arrange
    opened = services.get_or_create_editor("one", str(recipe))
    recipe.unlink()
    # Act
    again = services.get_or_create_editor("one", str(recipe))
    # Assert
    assert again is opened


def test_other_numbers_beside_the_same_recipe_are_a_change(recipe):
    # Arrange
    services.get_or_create_editor("one", str(recipe))
    numbers = next(recipe.with_name("chart_data").glob("*_y.csv"))
    numbers.write_text(numbers.read_text().replace("7", "9"))
    # Act
    editor = services.get_or_create_editor("one", str(recipe))
    # Assert
    assert list(editor.fig.get_axes()[0].lines[0].get_ydata()) == [4, 0, 9]


class _WriteOnce(logging.Handler):
    """Writes the recipe when the editor says that it has read it."""

    def __init__(self, recipe):
        super().__init__(logging.DEBUG)
        self.recipe = recipe

    def emit(self, record):
        if self.recipe and "Read " in record.getMessage():
            recipe, self.recipe = self.recipe, None
            _write(recipe, "written meanwhile")


@pytest.fixture
def written_meanwhile(recipe):
    logger = logging.getLogger("figrecipe._django.services")
    level, handler = logger.level, _WriteOnce(recipe)
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)
    services.get_or_create_editor("one", str(recipe))
    logger.removeHandler(handler)
    logger.setLevel(level)
    return recipe


def test_a_file_written_while_the_editor_opens_is_read_anew(written_meanwhile):
    # Arrange
    recipe = str(written_meanwhile)
    # Act
    editor = services.get_or_create_editor("one", recipe)
    # Assert
    assert _title(editor) == "written meanwhile"


def test_a_picture_opened_by_its_name_keeps_the_open_editor(recipe):
    # Arrange
    picture = str(recipe.with_suffix(".png"))
    opened = services.get_or_create_editor("one", picture)
    # Act
    known = opened._recipe_digest
    # Assert
    assert known == services.recipe_digest(recipe)


def test_a_new_figure_without_a_file_can_be_opened():
    # Arrange
    no_file = None
    # Act
    editor = services._create_editor(no_file)
    # Assert
    assert editor._recipe_digest is None
