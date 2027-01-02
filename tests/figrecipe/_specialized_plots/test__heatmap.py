"""Smoke import mirror for figrecipe._specialized_plots._heatmap.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._specialized_plots import conf_mat, heatmap


@pytest.mark.parametrize(
    ("cmap", "expected"),
    [("viridis", ["#fffdd0", "navy"]), ("Blues", ["navy", "#fffdd0"])],
)
def test_heatmap_annotation_colors_follow_the_cell(cmap, expected):
    # Arrange
    fig, ax = fr.subplots()
    values = np.array([[0.0, 1.0]])
    light_text = "#fffdd0"
    dark_text = "navy"

    # Act
    heatmap(
        ax, values, cmap=cmap, annot_color_light=dark_text, annot_color_dark=light_text
    )
    actual = [text.get_color() for text in ax.texts]
    fr.close(fig)

    # Assert
    assert actual == expected


def test_confusion_matrix_annotation_colors_follow_the_cell():
    # Arrange
    fig, ax = fr.subplots()
    values = np.array([[0, 1], [1, 0]])

    # Act
    conf_mat(ax, values, cmap="viridis", calc_bacc=False)
    actual = [text.get_color() for text in ax.texts]
    fr.close(fig)

    # Assert
    assert actual == ["white", "black", "black", "white"]


def test_heatmap_annotation_contrast_respects_per_cell_transparency():
    # Arrange
    fig, ax = fr.subplots()
    ax.set_facecolor("white")
    values = np.array([[0.0, 0.0]])
    alpha = np.array([[0.0, 1.0]])

    # Act
    heatmap(ax, values, cmap="viridis", vmin=0, vmax=1, alpha=alpha)
    actual = [text.get_color() for text in ax.texts]
    fr.close(fig)

    # Assert
    assert actual == ["black", "white"]


@pytest.mark.parametrize(
    ("matrix", "expected"),
    [
        ([[0.875, 0.125], [0.0625, 0.9375]], ["0.875", "0.125", "0.0625", "0.9375"]),
        ([[1000001, 0], [4, 2]], ["1,000,001", "0", "4", "2"]),
        ([[1000001.0, 0.0], [0.125, 2.0]], ["1,000,001", "0", "0.125", "2"]),
    ],
)
def test_standalone_confusion_matrix_displays_values(matrix, expected):
    # Arrange
    fig, ax = fr.subplots()

    # Act
    conf_mat(ax, np.array(matrix), calc_bacc=False)
    labels = [text.get_text() for text in ax.texts]
    fr.close(fig)

    # Assert
    assert labels == expected


def test_import__specialized_plots__heatmap_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._specialized_plots._heatmap"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path
