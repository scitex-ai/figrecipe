"""The saved recipe's style can restyle a figure without its plotting script."""

import warnings

import matplotlib as mpl
import numpy as np
import pytest
import yaml
from matplotlib import pyplot as plt

import figrecipe as fr


def test_canonical_recipe_sizes_restyle_an_existing_plot(tmp_path):
    # Arrange
    image = tmp_path / "scatter.png"
    points = np.array([[1, 2], [2, 4], [3, 3]])
    with mpl.rc_context():
        fr.load_style("SCITEX")
        figure, axis = fr.subplots()
        axis.scatter(points[:, 0], points[:, 1], label="Measurements")
        axis.scatter([2], [3], s=36)
        axis.set_xlabel("Length")
        axis.set_ylabel("Mass")
        axis.legend()
        fr.save(figure, image, validate=False, verbose=False)
        plt.close(figure.fig)

    recipe = image.with_suffix(".yaml")
    recorded = yaml.safe_load(recipe.read_text())
    recorded["figure"]["style"].update(
        axes_thickness_mm=0.5,
        fonts_axis_label_pt=11,
        fonts_tick_label_pt=10,
        fonts_legend_pt=9,
        markers_scatter_mm=1.6,
    )
    recipe.write_text(yaml.safe_dump(recorded))

    # Act
    with warnings.catch_warnings(record=True) as caught:
        figure, axis = fr.reproduce(recipe)
    axes = axis.ax
    measured = (
        axes.spines["bottom"].get_linewidth(),
        axes.xaxis.label.get_fontsize(),
        axes.yaxis.label.get_fontsize(),
        axes.get_xticklabels()[0].get_fontsize(),
        axes.get_yticklabels()[0].get_fontsize(),
        axes.get_legend().get_texts()[0].get_fontsize(),
        axes.collections[0].get_sizes()[0],
        axes.collections[1].get_sizes()[0],
    )
    replayed_points = axes.collections[0].get_offsets()
    plt.close(figure.fig)

    # Assert
    assert (
        measured,
        np.array_equal(replayed_points, points),
        any("ignored conflicting legacy size keys" in str(w.message) for w in caught),
    ) == (
        pytest.approx((0.5 * 72 / 25.4, 11, 11, 10, 10, 9, (1.6 * 72 / 25.4) ** 2, 36)),
        True,
        True,
    )
