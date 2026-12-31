"""Targeted checks for the full plotting example."""

import os
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

EXAMPLE = (
    Path(__file__).resolve().parents[2] / "examples" / "02_plot_and_reproduce_all.py"
)


def run_plot_overview(workdir, selection, *args):
    return subprocess.run(
        [sys.executable, str(EXAMPLE), *args],
        cwd=workdir,
        env={
            **os.environ,
            "FIGRECIPE_DEV_REPRESENTATIVE_PLOTS": selection,
            "SCITEX_SESSION_OUT_DIR": str(workdir / "session"),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_plot_overview_help_shows_how_to_skip_comparison(tmp_path):
    # Arrange
    flag = "--no-pixel-perfect"
    # Act
    completed = run_plot_overview(tmp_path, "plot", "--help")
    # Assert
    assert (completed.returncode, flag in completed.stdout) == (0, True)


def test_plot_overview_saves_one_validated_plot_in_caller_directory(tmp_path):
    # Arrange
    output = tmp_path / "02_plot_and_reproduce_all_out"
    # Act
    completed = run_plot_overview(tmp_path, "plot")
    original = output / "plot_plot.png"
    replay = output / "plot_plot_reproduced.png"
    # Assert
    assert (
        completed.returncode == 0
        and original.is_file()
        and replay.is_file()
        and original.read_bytes() == replay.read_bytes()
    ), completed.stdout + completed.stderr


def test_plot_overview_rejects_selection_that_matches_no_plots(tmp_path):
    # Arrange
    unknown_plot = "does-not-exist"
    # Act
    completed = run_plot_overview(tmp_path, unknown_plot)
    # Assert
    assert (completed.returncode, "No plot demos selected" in completed.stderr) == (
        1,
        True,
    )


def test_plot_overview_reports_batch_failure_to_the_runner(tmp_path):
    # Arrange
    output = tmp_path / "02_plot_and_reproduce_all_out"
    (output / "plot_plot.png").mkdir(parents=True)
    # Act
    completed = run_plot_overview(tmp_path, "plot", "--pixel-perfect")
    # Assert
    assert (completed.returncode, "Failed plots" in completed.stderr) == (1, True)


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
