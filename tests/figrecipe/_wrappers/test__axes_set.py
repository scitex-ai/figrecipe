"""``ax.set(...)`` is kept in the recipe like the single ``set_...`` calls."""

import matplotlib.pyplot as plt

import figrecipe as fr


def test_what_set_says_is_in_the_figure_drawn_again(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1])
    ax.set(xlabel="time", ylabel="size", title="Growth", ylim=(0, 3))
    fig.save_recipe(tmp_path / "f.yaml")
    # Act
    _again, axes = fr.reproduce(tmp_path / "f.yaml")
    # Assert
    assert (
        axes.get_xlabel(),
        axes.get_ylabel(),
        axes.get_title(),
        axes.get_ylim(),
    ) == (
        "time",
        "size",
        "Growth",
        (0.0, 3.0),
    )


def test_set_still_takes_a_setting_that_is_not_recorded():
    # Arrange
    fig, ax = fr.subplots()
    # Act
    ax.set(fc="0.5")
    colour = ax.get_facecolor()
    plt.close(fig.fig)
    # Assert
    assert colour == (0.5, 0.5, 0.5, 1.0)
