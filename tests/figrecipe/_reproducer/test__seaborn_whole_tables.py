"""seaborn figures are drawn again with their table and their random numbers."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import figrecipe as fr

pytest.importorskip("seaborn")

VALUES = np.linspace(0, 5, 20)
TABLE = pd.DataFrame({"g": ["a", "b"] * 10, "v": VALUES})
GRID = pd.DataFrame(np.arange(6.0).reshape(2, 3), columns=list("abc"))
NAMED = GRID.rename_axis(index="row", columns="column")

FIGURES = {
    "heatmap by position": lambda sns, ax: sns.heatmap(GRID, ax=ax),
    "heatmap by name": lambda sns, ax: sns.heatmap(data=GRID, ax=ax),
    "heatmap of an array": lambda sns, ax: sns.heatmap(GRID.to_numpy(), ax=ax),
    "heatmap of lists": lambda sns, ax: sns.heatmap([[1, 2], [3, 4]], ax=ax),
    "heatmap with names": lambda sns, ax: sns.heatmap(NAMED, annot=True, ax=ax),
    "heatmap with a mask": lambda sns, ax: sns.heatmap(GRID, mask=GRID > 3, ax=ax),
    "strips": lambda sns, ax: sns.stripplot(data=TABLE, x="g", y="v", ax=ax),
    "table by position": lambda sns, ax: sns.scatterplot(TABLE, x="v", y="v", ax=ax),
    "boxes of a table": lambda sns, ax: sns.boxplot(data=GRID, ax=ax),
    "bars with intervals": lambda sns, ax: sns.barplot(data=TABLE, x="g", y="v", ax=ax),
}


@pytest.mark.parametrize("name", FIGURES)
def test_a_seaborn_figure_is_drawn_again_from_its_recipe(tmp_path, name):
    # Arrange
    fig, ax = fr.subplots()
    FIGURES[name](fr.sns, ax)
    # Act
    _image, _recipe, result = fr.save(fig, tmp_path / "f.png", verbose=False)
    plt.close(fig.fig)
    # Assert
    assert result.valid


def test_the_names_of_a_table_are_in_the_figure_drawn_again(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    fr.sns.heatmap(NAMED, ax=ax)
    fig.save_recipe(tmp_path / "f.yaml")
    # Act
    _again, axes = fr.reproduce(tmp_path / "f.yaml")
    # Assert
    names = [text.get_text() for text in axes.get_xticklabels()]
    assert (names, axes.get_xlabel(), axes.get_ylabel()) == (
        ["a", "b", "c"],
        "column",
        "row",
    )


def test_a_strip_plot_draws_the_points_it_draws_without_figrecipe():
    # Arrange
    import seaborn as sns

    state = np.random.get_state()
    np.random.seed(1)
    plain, axes = plt.subplots()
    sns.stripplot(data=TABLE, x="g", y="v", ax=axes)
    expected = axes.collections[0].get_offsets().tolist(), np.random.uniform()
    # Act
    np.random.seed(1)
    fig, ax = fr.subplots()
    fr.sns.stripplot(data=TABLE, x="g", y="v", ax=ax)
    drawn = ax.collections[0].get_offsets().tolist(), np.random.uniform()
    np.random.set_state(state)
    plt.close(plain)
    plt.close(fig.fig)
    # Assert
    assert drawn == expected
