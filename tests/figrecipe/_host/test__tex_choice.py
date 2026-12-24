"""A recipe with LaTeX text is drawn when the person who draws says so."""

import matplotlib as mpl
import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._tex_choice import tex_is_chosen
from tests.figrecipe._host.test__tex import (  # noqa: F401 - in_a_host is a fixture
    _environment,
    _in_a_font_mapping,
    _in_a_positional_mapping,
    _in_a_text_option,
    _in_pgf,
    _in_preamble,
    _in_rcparams,
    _in_the_figure_title,
    _recipe,
    in_a_host,
)

SWITCHED_ON = [
    _in_rcparams,
    _in_a_text_option,
    _in_a_font_mapping,
    _in_a_positional_mapping,
    _in_the_figure_title,
]


@pytest.mark.parametrize("edit", SWITCHED_ON)
def test_a_recipe_with_tex_text_asks_for_the_choice(tmp_path, edit):
    # Arrange
    path = _recipe(tmp_path, edit)
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="allow_tex=True"):
        fr.reproduce(path)


def test_a_composed_figure_asks_for_the_choice_too(tmp_path):
    # Arrange
    path = str(_recipe(tmp_path, _in_a_text_option))
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="allow_tex"):
        fr.compose(sources={(0, 0): path}, layout=(1, 1))


@pytest.mark.parametrize("edit", [_in_preamble, _in_pgf])
def test_settings_of_tex_alone_change_nothing(tmp_path, edit):
    # Arrange
    path = _recipe(tmp_path, edit)
    # Act
    fig, _ = fr.reproduce(path)
    # Assert
    assert fig.fig.axes[0].title.get_usetex() is False


def test_the_environment_says_it_for_the_command_line(tmp_path):
    # Arrange
    path = _recipe(tmp_path, _in_a_text_option)
    # Act
    with _environment(FIGRECIPE_ALLOW_TEX="1"):
        fig, _ = fr.reproduce(path)
    # Assert
    assert fig.fig.axes[0].title.get_usetex() is True


def test_a_script_that_uses_tex_has_chosen_it():
    # Arrange
    before = tex_is_chosen()
    # Act
    with mpl.rc_context({"text.usetex": True}):
        chosen = tex_is_chosen()
    # Assert
    assert (before, chosen) == (False, True)


def test_the_choice_ends_with_its_block():
    # Arrange
    said = []
    # Act
    with fr.allow_tex():
        said.append(tex_is_chosen())
    said.append(tex_is_chosen())
    # Assert
    assert said == [True, False]


def test_no_word_brings_tex_into_a_host(tmp_path, in_a_host):  # noqa: F811
    # Arrange
    path = _recipe(tmp_path, _in_rcparams)
    # Act
    # Assert
    with (
        _environment(FIGRECIPE_ALLOW_TEX="1"),
        pytest.raises(HostRefusal, match="not available here"),
    ):
        fr.reproduce(path, allow_tex=True)


def test_numbers_of_a_figure_are_no_answer_to_the_question():
    # Arrange
    import numpy as np

    from figrecipe._host._tex_choice import check_recipe_tex

    record = {"args": [{"data": np.arange(3)}, [1, 2, {"usetex": False}]], "usetex": None}
    # Act
    answer = check_recipe_tex(record)
    # Assert
    assert answer is None


def test_the_choice_is_asked_for_deep_in_a_list():
    # Arrange
    from figrecipe._host._tex_choice import check_recipe_tex

    record = {"args": [1, "x", {"fontdict": {"usetex": 1}}]}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="allow_tex"):
        check_recipe_tex(record)
