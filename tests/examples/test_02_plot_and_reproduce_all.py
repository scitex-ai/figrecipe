"""Targeted checks for the full plotting example."""

import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

EXAMPLE = (
    Path(__file__).resolve().parents[2] / "examples" / "02_plot_and_reproduce_all.py"
)


def test_example_file_exists_on_disk():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    actually_exists = target.exists()
    # Assert
    assert actually_exists, f"missing example: {target}"


def test_example_compiles_under_py_compile():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    completed = subprocess.run(
        [sys.executable, "-m", "py_compile", str(target)],
        check=False,
        capture_output=True,
    )
    # Assert
    assert completed.returncode == 0, completed.stderr.decode(errors="replace")


@pytest.mark.parametrize(
    "plot_type",
    [
        "bar",
        "barh",
        "fill",
        "fill_between",
        "fill_betweenx",
        "stackplot",
        "stairs",
        "stem",
        "step",
    ],
)
def test_grouped_gallery_legend_sits_clear_of_the_axes(tmp_path, plot_type):
    # Arrange
    import figrecipe as fr
    from figrecipe._dev import get_plotter

    fig, ax = get_plotter(plot_type)(fr, np.random.default_rng(42))
    # Act
    with warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")
        fr.save(fig, tmp_path / f"{plot_type}.png", verbose=False)
    fig.fig.canvas.draw()
    renderer = fig.fig.canvas.get_renderer()
    legend_bounds = ax.get_legend().get_window_extent(renderer)
    axes_bounds = ax.get_window_extent(renderer)
    # Assert
    assert (
        legend_bounds.x0 > axes_bounds.x1,
        [
            str(message.message)
            for message in messages
            if "legend overlaps" in str(message.message)
        ],
    ) == (True, [])
