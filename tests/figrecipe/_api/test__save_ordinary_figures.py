"""Ordinary figures that differed from their own recipe (issue 636).

``fr.save`` draws the recipe again and refuses a figure that differs, so a save
that returns is the proof.
"""

import matplotlib.pyplot as plt
import numpy as np
import pytest

import figrecipe as fr

X = np.linspace(0, 5, 20)

FIGURES = {
    "xticks below zero": lambda ax: (ax.plot(X - 2, X), ax.set(xticks=[-2, 0, 2])),
    "xticks": lambda ax: (ax.plot(X, X), ax.set(xticks=[0, 2, 4])),
    "yticks": lambda ax: (ax.plot(X, X - 2), ax.set(yticks=[-2, 0, 2])),
    "labels": lambda ax: (ax.plot(X, X), ax.set(xlabel="x", ylabel="y", title="t")),
    "stem": lambda ax: ax.stem(X, X),
    "violins at years": lambda ax: ax.violinplot([X, X + 1], positions=[2020, 2024]),
    "violins with means": lambda ax: ax.violinplot([X, X**2], showmeans=True),
}


@pytest.mark.parametrize("name", FIGURES)
def test_an_ordinary_figure_is_drawn_again_from_its_recipe(tmp_path, name):
    # Arrange
    fig, ax = fr.subplots()
    FIGURES[name](ax)
    # Act
    _image, recipe, result = fr.save(fig, tmp_path / "f.png", verbose=False)
    plt.close(fig.fig)
    # Assert
    assert (recipe.exists(), result.valid) == (True, True)


def test_the_baseline_of_a_stem_plot_keeps_its_own_colour(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    drawn = ax.stem(X, X)
    fr.save(fig, tmp_path / "f.png", verbose=False, validate=False)
    # Act
    _again, axes = fr.reproduce(tmp_path / "f.yaml")
    # Assert
    from matplotlib.colors import same_color

    assert same_color(axes.lines[1].get_color(), drawn.baseline.get_color())
