"""Marks stay inside the axes when a limit cuts the data, for every plot type."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

import figrecipe as fr

X = np.linspace(0.0, 10.0, 21)
Y = 5.0 + 4.0 * np.sin(X)
GRID = np.add.outer(X, X)
SIGNAL = np.sin(np.arange(512) / 3.0) + 1.5

#: Every plot type that the style draws without clipping, plus the ones that
#: matplotlib always clips (boxplot, violinplot, stem): one real call each.
CALLS = {
    "plot": lambda ax: ax.plot(X, Y, marker="o"),
    "scatter": lambda ax: ax.scatter(X, Y),
    "bar": lambda ax: ax.bar(X, Y, width=0.4, yerr=0.5),
    "barh": lambda ax: ax.barh(X, Y, height=0.4),
    "hist": lambda ax: ax.hist(Y, bins=5),
    "step": lambda ax: ax.step(X, Y),
    "fill": lambda ax: ax.fill(X, Y),
    "fill_between": lambda ax: ax.fill_between(X, Y),
    "fill_betweenx": lambda ax: ax.fill_betweenx(X, Y),
    "errorbar": lambda ax: ax.errorbar(X, Y, yerr=1.0, xerr=0.3, capsize=2),
    "hlines": lambda ax: ax.hlines(Y, 0, 10),
    "vlines": lambda ax: ax.vlines(X, 0, 10),
    "quiver": lambda ax: ax.quiver(X, Y, np.ones(21), np.ones(21)),
    "hexbin": lambda ax: ax.hexbin(X, Y, gridsize=8),
    "pcolormesh": lambda ax: ax.pcolormesh(X, X, GRID),
    "pcolor": lambda ax: ax.pcolor(X, X, GRID),
    "imshow": lambda ax: ax.imshow(GRID, aspect="auto"),
    "stackplot": lambda ax: ax.stackplot(X, Y, Y),
    "stairs": lambda ax: ax.stairs(Y[1:], X),
    "broken_barh": lambda ax: ax.broken_barh([(0, 4), (6, 4)], (2, 6)),
    "eventplot": lambda ax: ax.eventplot([X, X], lineoffsets=[2, 8]),
    "ecdf": lambda ax: ax.ecdf(Y),
    "psd": lambda ax: ax.psd(SIGNAL),
    "csd": lambda ax: ax.csd(SIGNAL, SIGNAL),
    "cohere": lambda ax: ax.cohere(SIGNAL, SIGNAL + X.sum()),
    "magnitude_spectrum": lambda ax: ax.magnitude_spectrum(SIGNAL),
    "phase_spectrum": lambda ax: ax.phase_spectrum(SIGNAL),
    "specgram": lambda ax: ax.specgram(SIGNAL),
    "acorr": lambda ax: ax.acorr(SIGNAL),
    "axvspan": lambda ax: (ax.plot(X, Y), ax.axvspan(0, 10, alpha=0.3)),
    "axhspan": lambda ax: (ax.plot(X, Y), ax.axhspan(0, 10, alpha=0.3)),
    "axvline": lambda ax: (ax.plot(X, Y), ax.axvline(0), ax.axvline(10)),
    "axhline": lambda ax: (ax.plot(X, Y), ax.axhline(1), ax.axhline(9)),
    "boxplot": lambda ax: ax.boxplot([Y, Y + 1]),
    "violinplot": lambda ax: ax.violinplot([Y, Y + 1]),
    "stem": lambda ax: ax.stem(X, Y),
}

#: ``stem`` replays its baseline with another line width, cut or not.
REPLAYED_EXACTLY = [name for name in CALLS if name != "stem"]


def cut_figure(name, axis):
    """The figure with 30% of the data range cut off at each end of ``axis``."""
    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    CALLS[name](ax)
    lo, hi = getattr(ax, f"get_{axis}lim")()
    getattr(ax, f"set_{axis}lim")(lo + 0.3 * (hi - lo), hi - 0.3 * (hi - lo))
    return fig, ax._ax


def drawn(mpl_ax):
    canvas = mpl_ax.figure.canvas
    canvas.draw()
    return np.asarray(canvas.buffer_rgba()).copy()


def pixels_outside_the_axes_from_marks(mpl_ax):
    """How many pixels beyond the axes box change when the marks are hidden."""
    with_marks = drawn(mpl_ax)
    for mark in [*mpl_ax.lines, *mpl_ax.patches, *mpl_ax.collections, *mpl_ax.images]:
        mark.set_visible(False)
    changed = (with_marks != drawn(mpl_ax)).any(axis=2)
    box, height = mpl_ax.bbox, changed.shape[0]
    edge = 3  # a line drawn from edge to edge ends in a cap this wide
    changed[
        int(height - box.y1) - edge : int(height - box.y0) + edge,
        int(box.x0) - edge : int(box.x1) + edge,
    ] = False
    return int(changed.sum())


@pytest.mark.parametrize("axis", ["x", "y"])
@pytest.mark.parametrize("name", CALLS)
def test_no_mark_leaves_the_axes_when_a_limit_cuts(name, axis, tmp_path):
    # Arrange
    fig, ax = cut_figure(name, axis)
    # Act
    fr.save(fig, tmp_path / "f.png", validate=False, verbose=False)
    # Assert
    assert pixels_outside_the_axes_from_marks(ax) == 0


@pytest.mark.parametrize("axis", ["x", "y"])
@pytest.mark.parametrize("name", REPLAYED_EXACTLY)
def test_recipe_reproduces_the_cut_figure_exactly(name, axis, tmp_path):
    # Arrange
    fig, _ = cut_figure(name, axis)
    fr.save(fig, tmp_path / "f.png", validate=False, verbose=False)
    # Act
    again, _ = fr.reproduce(tmp_path / "f.yaml")
    fr.save(again, tmp_path / "again.png", validate=False, verbose=False)
    # Assert
    first, second = (plt.imread(tmp_path / n) for n in ("f.png", "again.png"))
    assert np.array_equal(first, second)


def test_marks_on_a_limit_stay_whole(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    (line,) = ax.plot([0, 1], [0, 1], marker="o")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    # Act
    fr.save(fig, tmp_path / "f.png", validate=False, verbose=False)
    # Assert
    assert line.get_clip_on() is False


def test_clipping_follows_the_limits_of_each_save(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    (line,) = ax.plot([0, 1], [0, 1])
    ax.set_ylim(0.5, 1)
    fr.save(fig, tmp_path / "cut.png", validate=False, verbose=False)
    ax.set_ylim(0, 1)
    # Act
    fr.save(fig, tmp_path / "whole.png", validate=False, verbose=False)
    # Assert
    assert line.get_clip_on() is False


def test_a_clip_on_the_caller_wrote_is_kept(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    (scale_bar,) = ax.plot([0, 1], [-1, -1], clip_on=False)
    ax.set_ylim(0, 1)
    # Act
    fr.save(fig, tmp_path / "f.png", validate=False, verbose=False)
    # Assert
    assert scale_bar.get_clip_on() is False


def test_an_in_memory_image_is_clipped_too():
    # Arrange
    import io

    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    bars = ax.bar([0, 1], [2, 3])
    ax.set_ylim(1, 4)
    # Act
    fig.savefig(io.BytesIO(), format="png")
    # Assert
    assert all(bar.get_clip_on() for bar in bars)


def test_log_bars_do_not_reach_below_the_axes(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    fig, ax = fr.subplots()
    ax.bar([0, 1, 2], [10, 100, 1000])
    ax.set_yscale("log")
    # Act
    fr.save(fig, tmp_path / "f.png", validate=False, verbose=False)
    # Assert
    assert pixels_outside_the_axes_from_marks(ax._ax) == 0
