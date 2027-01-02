"""Save and replay the stacking order of an axis grid and its data."""

import numpy as np
import pytest
from PIL import Image

import figrecipe as fr


def _bar_chart():
    fig, ax = fr.subplots()
    ax.bar([0, 1, 2], [50, 30, 10], id="bars")
    ax.grid(True, axis="y", color="red", linewidth=2)
    return fig, ax


@pytest.mark.parametrize("axisbelow", [True, False, "line"])
def test_saved_grid_matches_bar_chart(axisbelow, tmp_path):
    # Arrange
    fig, ax = _bar_chart()
    ax.set_axisbelow(axisbelow)

    # Act
    original, recipe, result = fr.save(
        fig, tmp_path / "chart.png", validate_error_level="error", verbose=False
    )
    replay, axes = fr.reproduce(recipe)
    rendered = tmp_path / "replay.png"
    fr.save(replay, rendered, save_recipe=False, verbose=False)

    # Assert
    with Image.open(original) as before, Image.open(rendered) as after:
        assert (axes.get_axisbelow(), result.mse, np.array_equal(before, after)) == (
            axisbelow,
            0,
            True,
        )


@pytest.mark.parametrize("axisbelow", [True, False])
def test_save_names_unrecorded_grid_order(axisbelow, tmp_path):
    # Arrange: calling the raw Matplotlib axes bypasses FigRecipe recording.
    fig, ax = _bar_chart()
    ax.ax.set_axisbelow(axisbelow)

    # Act
    # Assert
    with pytest.raises(ValueError, match="set_axisbelow"):
        fr.save(
            fig, tmp_path / "chart.png", validate_error_level="error", verbose=False
        )
