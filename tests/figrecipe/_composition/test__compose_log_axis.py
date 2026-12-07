"""A composed log-y panel keeps its y-range and its tick labels."""

import numpy as np
import pytest

import figrecipe as fr


def _in_view_ticks(ax):
    ax.figure.canvas.draw()
    lo, hi = sorted(ax.get_ylim())
    return [
        (round(float(v), 6), t.get_text())
        for v, t in zip(ax.get_yticks(), ax.get_yticklabels())
        if lo <= v <= hi
    ]


@pytest.fixture
def log_panel(tmp_path):
    """Save a small log-y panel; return its recipe and the source axes state."""
    fr.load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=30)
    x = np.arange(1, 11)
    ax.plot(x, 10.0 ** (x / 2.0), id="growth")
    ax.set_yscale("log")
    ax.set_ylim(1, 1e6)
    _img, recipe, _ = fr.save(
        fig, tmp_path / "panel.png", verbose=False, validate=False
    )
    src = fig.fig.axes[0]
    return recipe, src.get_ylim(), _in_view_ticks(src)


@pytest.fixture
def composed_axes(log_panel, tmp_path):
    """Compose the panel at a different width and save it (the user path)."""
    recipe, _ylim, _ticks = log_panel
    cfig, _ = fr.compose(sources={(0, 0): str(recipe)}, layout=(1, 1), width_mm=90)
    fr.save(cfig, tmp_path / "composed.png", verbose=False, validate=False)
    return cfig.fig.axes[0]


def test_composed_log_panel_keeps_its_y_range(log_panel, composed_axes):
    # Arrange
    _recipe, ylim, _ticks = log_panel
    # Act
    got = composed_axes.get_ylim()
    # Assert
    assert got == pytest.approx(ylim)


def test_composed_log_panel_keeps_its_scale(composed_axes):
    # Arrange
    axis = composed_axes.yaxis
    # Act
    scale = axis.get_scale()
    # Assert
    assert scale == "log"


def test_composed_log_panel_keeps_its_tick_labels(log_panel, composed_axes):
    # Arrange
    _recipe, _ylim, ticks = log_panel
    # Act
    got = _in_view_ticks(composed_axes)
    # Assert
    assert got == ticks


def test_log_ticks_follow_the_style_tick_count(log_panel):
    # Arrange: SCITEX asks for 3-4 ticks; 1..1e6 gives every second decade
    _recipe, _ylim, ticks = log_panel
    # Act
    values = [v for v, _label in ticks]
    # Assert
    assert values == [1.0, 100.0, 10000.0, 1000000.0]


def test_short_log_axis_still_gets_labelled_ticks(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=30)
    ax.plot([1, 2, 3], [2, 5, 20], id="short")
    ax.set_yscale("log")
    ax.set_ylim(2, 20)
    fr.save(fig, tmp_path / "short.png", verbose=False, validate=False)
    # Act
    labels = [label for _v, label in _in_view_ticks(fig.fig.axes[0]) if label]
    # Assert
    assert len(labels) >= 3
