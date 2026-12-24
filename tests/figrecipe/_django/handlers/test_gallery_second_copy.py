"""Adding a template again never writes over the figure made from the first copy."""

import matplotlib

matplotlib.use("Agg")

import pytest

pytest.importorskip("django")

import figrecipe as fr
from figrecipe._django.handlers.gallery import copy_template_into

TEMPLATE = "plot_specgram"


@pytest.fixture
def edited(tmp_path):
    """A folder with a copy of the template whose recipe and data were changed."""
    recipe = tmp_path / copy_template_into(TEMPLATE, tmp_path)
    recipe.write_text(recipe.read_text() + "\n# mine\n")
    data = next(p for p in (tmp_path / f"{TEMPLATE}_data").rglob("*") if p.is_file())
    data.write_bytes(data.read_bytes() + b"\n")
    return tmp_path


def _contents(folder):
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_an_edited_figure_and_its_data_stay_as_they_are(edited):
    # Arrange
    before = _contents(edited)
    # Act
    copy_template_into(TEMPLATE, edited)
    # Assert
    assert before.items() <= _contents(edited).items()


def test_the_new_copy_gets_a_name_of_its_own(edited):
    # Arrange
    names = []
    # Act
    names.append(copy_template_into(TEMPLATE, edited))
    # Assert
    assert names == [f"{TEMPLATE}_2.yaml"]


def test_the_new_copy_is_drawn_from_its_own_data(edited):
    # Arrange
    name = copy_template_into(TEMPLATE, edited)
    (edited / f"{TEMPLATE}_data").rename(edited / "gone")
    # Act
    fig, _ = fr.reproduce(edited / name)
    # Assert
    assert fig.get_axes()[0].images


def test_an_untouched_copy_is_used_again(tmp_path):
    # Arrange
    first = copy_template_into(TEMPLATE, tmp_path)
    # Act
    second = copy_template_into(TEMPLATE, tmp_path)
    # Assert
    assert (second, len(list(tmp_path.glob("*.yaml")))) == (first, 1)


def test_a_third_copy_finds_the_next_name(edited):
    # Arrange
    second = edited / copy_template_into(TEMPLATE, edited)
    second.write_text(second.read_text() + "\n# mine, too\n")
    # Act
    third = copy_template_into(TEMPLATE, edited)
    # Assert
    assert third == f"{TEMPLATE}_3.yaml"
