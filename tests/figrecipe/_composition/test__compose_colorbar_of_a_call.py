"""A colorbar that a call drew itself keeps its place in a composed figure (issue 526)."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

import figrecipe as fr


@pytest.fixture
def panels(tmp_path):
    pytest.importorskip("seaborn")
    paths = []
    for name in ("heat", "conf"):
        fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=40)
        if name == "heat":
            fig.colorbar(ax.imshow(np.arange(12.0).reshape(3, 4)), ax=ax, label="value")
        else:
            ax.stx_conf_mat(np.array([[9, 1], [2, 8]]), cbar=True)
        _image, recipe, _ = fr.save(fig, tmp_path / f"{name}.png", verbose=False)
        plt.close(fig.fig)
        paths.append(str(recipe))
    return paths


@pytest.fixture
def composed(panels):
    fig, _axes = fr.compose(
        sources={(0, i): path for i, path in enumerate(panels)},
        layout=(1, 2),
        panel_labels=True,
    )
    yield fig
    plt.close(fig.fig)


def test_every_panel_brings_its_colorbar(composed):
    # Arrange
    panels_and_colorbars = 4
    # Act
    axes = composed.fig.axes
    # Assert
    assert len(axes) == panels_and_colorbars


def test_the_composed_figure_is_drawn_again_from_its_recipe(composed, tmp_path):
    # Arrange
    target = tmp_path / "composed.png"
    # Act
    _image, _recipe, result = fr.save(composed, target, verbose=False)
    # Assert
    assert result.valid
