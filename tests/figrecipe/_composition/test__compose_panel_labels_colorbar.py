#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Composed panel labels clear every decoration; composed colorbars survive.

Three real recipe panels, built from synthetic data:

* A -- a wide equal-aspect image with a title (its axes box is shorter than
  its cell, which used to drop its label far below the others);
* B -- a heatmap with a labelled colorbar (``fig.colorbar(im, ax=ax, label=)``);
* C -- a scatter whose top y tick label is "1.00" (which the old fixed-offset
  label sat on) and which has a y label.

They are composed both on a grid and tiled (mm-based), saved, and checked on
the rendered figure: no label box touches any tick label, axis label, title,
legend text or axes frame; labels in a row share one height; the colorbar is
present in the composed figure and in its reproduction.

AAA-structured, no mocks.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest

COLORBAR_LABEL = "Fraction of row"


def _close(fig):
    plt.close(fig._fig if hasattr(fig, "_fig") else fig)


@pytest.fixture(scope="module")
def panel_recipes(tmp_path_factory):
    import figrecipe as fr

    out = tmp_path_factory.mktemp("panels")
    rng = np.random.default_rng(0)
    paths = []

    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=40)
    ax.imshow(rng.random((20, 50)), cmap="gray_r")
    ax.set_title("Wide image")
    paths.append(out / "a.png")
    fr.save(fig, paths[-1], validate=False, verbose=False)
    _close(fig)

    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=40)
    image = ax.imshow(rng.random((10, 10)), cmap="Blues", vmin=0, vmax=1)
    fig.colorbar(image, ax=ax, label=COLORBAR_LABEL)
    ax.set_xticks(range(10))
    ax.set_yticks(range(10))
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("Heatmap")
    paths.append(out / "b.png")
    fr.save(fig, paths[-1], validate=False, verbose=False)
    _close(fig)

    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=40)
    ax.plot(np.arange(10), 0.8 + 0.2 * rng.random(10), "o", label="model")
    ax.set_ylim(0.8, 1)
    ax.set_xlabel("Class")
    ax.set_ylabel("Recall (test set)")
    ax.set_title("Recall")
    ax.legend()
    paths.append(out / "c.png")
    fr.save(fig, paths[-1], validate=False, verbose=False)
    _close(fig)

    return [str(p.with_suffix(".yaml")) for p in paths]


def _compose(recipes, mode):
    import figrecipe as fr

    if mode == "grid":
        return fr.compose(
            sources={(0, i): r for i, r in enumerate(recipes)},
            layout=(1, 3),
            gap_mm=6,
            panel_labels=True,
        )
    return fr.compose(
        layout=[["A", "B", "C"]],
        sources=dict(zip("ABC", recipes)),
        gap_mm=6,
        panel_labels=True,
    )


def _saved(recipes, mode, tmp_path):
    """Compose and save (labels are re-settled at save), return the figure."""
    import figrecipe as fr

    fig, _ = _compose(recipes, mode)
    fr.save(fig, tmp_path / f"{mode}.png", validate=False, verbose=False)
    return fig._fig


def _labels(mpl_fig):
    return [
        t
        for ax in mpl_fig.axes
        for t in ax.texts
        if getattr(t, "_figrecipe_compose_panel", None) is not None
    ]


def _decoration_boxes(mpl_fig, renderer):
    """Window extents of every tick label, axis label, title, legend text, frame."""
    boxes = []
    for ax in mpl_fig.axes:
        if not ax.get_visible():
            continue
        boxes.append(ax.get_window_extent(renderer))
        texts = [*ax.get_xticklabels(), *ax.get_yticklabels()]
        texts += [ax.xaxis.label, ax.yaxis.label, ax.title, ax._left_title]
        texts += [ax._right_title]
        legend = ax.get_legend()
        if legend is not None:
            texts += list(legend.get_texts())
        for t in texts:
            if t.get_visible() and t.get_text():
                boxes.append(t.get_window_extent(renderer))
    return boxes


def _overlaps(a, b):
    return a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1


@pytest.mark.parametrize("mode", ["grid", "tiled"])
def test_panel_labels_touch_no_decoration(panel_recipes, tmp_path, mode):
    # Arrange
    mpl_fig = _saved(panel_recipes, mode, tmp_path)
    mpl_fig.canvas.draw()
    renderer = mpl_fig.canvas.get_renderer()
    label_boxes = [t.get_window_extent(renderer) for t in _labels(mpl_fig)]
    decorations = _decoration_boxes(mpl_fig, renderer)

    # Act
    hits = [
        (i, d)
        for i, lb in enumerate(label_boxes)
        for d in decorations
        if _overlaps(lb, d)
    ]

    # Assert
    assert len(label_boxes) == 3 and not hits
    plt.close(mpl_fig)


@pytest.mark.parametrize("mode", ["grid", "tiled"])
def test_panel_labels_in_a_row_share_one_height(panel_recipes, tmp_path, mode):
    # Arrange
    mpl_fig = _saved(panel_recipes, mode, tmp_path)
    mpl_fig.canvas.draw()
    renderer = mpl_fig.canvas.get_renderer()

    # Act
    tops = [t.get_window_extent(renderer).y1 for t in _labels(mpl_fig)]

    # Assert
    assert max(tops) - min(tops) < 1.0
    plt.close(mpl_fig)


@pytest.mark.parametrize("mode", ["grid", "tiled"])
def test_panel_labels_sit_on_the_canvas(panel_recipes, tmp_path, mode):
    # Arrange
    mpl_fig = _saved(panel_recipes, mode, tmp_path)
    mpl_fig.canvas.draw()
    renderer = mpl_fig.canvas.get_renderer()
    canvas = mpl_fig.bbox

    # Act
    outside = [
        t.get_text()
        for t in _labels(mpl_fig)
        for b in [t.get_window_extent(renderer)]
        if b.x0 < canvas.x0 or b.y1 > canvas.y1
    ]

    # Assert
    assert outside == []
    plt.close(mpl_fig)


def _colorbar_labels(mpl_fig):
    return [ax.get_ylabel() for ax in mpl_fig.axes if ax.get_ylabel() == COLORBAR_LABEL]


@pytest.mark.parametrize("mode", ["grid", "tiled"])
def test_composed_panel_keeps_its_colorbar(panel_recipes, tmp_path, mode):
    # Arrange
    mpl_fig = _saved(panel_recipes, mode, tmp_path)

    # Act
    found = _colorbar_labels(mpl_fig)

    # Assert
    assert found == [COLORBAR_LABEL]
    plt.close(mpl_fig)


@pytest.mark.parametrize("mode", ["grid", "tiled"])
def test_reproduced_composite_keeps_colorbar_and_labels(panel_recipes, tmp_path, mode):
    # Arrange
    import figrecipe as fr

    mpl_fig = _saved(panel_recipes, mode, tmp_path)
    plt.close(mpl_fig)

    # Act
    repro, _ = fr.reproduce(tmp_path / f"{mode}.yaml")
    state = (
        _colorbar_labels(repro._fig),
        sorted(t.get_text() for t in _labels(repro._fig)),
    )

    # Assert
    assert state == ([COLORBAR_LABEL], ["A", "B", "C"])
    _close(repro)
