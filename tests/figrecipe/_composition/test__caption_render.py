#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Composed-figure caption-band tests (operator-approved redesign).

A composed figure's FIGURE-LEVEL caption routes through the same additive
``add_figure_caption`` as single figures, so it must obey the same rule: the
composed figure GROWS by a caption band and the caption NEVER overlaps the
panels (or the per-panel ``(A)/(B)`` labels, which are re-placed against the
post-band panel positions).

AAA-structured (STX-TQ002), one assertion each (STX-TQ007), no mocks.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest

_COMPOSED_CAPTION = (
    "Prospective seizure-vs-interictal prediction across an expanding, "
    "leakage-free training window, comparing the clinical-only model against "
    "the SLE-augmented model. Panel A shows the learning curve; panel B shows "
    "the matched sample-size growth. Bands are 95% bootstrap confidence "
    "intervals; faint traces are individual patients."
)


def _two_source_recipes(tmp_path):
    """Save two single-axes recipes and return their paths."""
    import figrecipe as fr

    paths = []
    for i in range(2):
        fig, ax = fr.subplots(1, 1, axes_width_mm=60, axes_height_mm=45)
        ax.plot([0, 1, 2, 3], [0, 1, 4, 9])
        recipe = tmp_path / f"src{i}.yaml"
        fr.save(fig, str(recipe), validate=False, verbose=False)
        mpl = fig._fig if hasattr(fig, "_fig") else fig
        plt.close(mpl)
        paths.append(str(recipe))
    return paths


def _rects_overlap(a, b):
    """True when two (x0, y0, x1, y1) rectangles overlap with positive area."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def test_composed_caption_never_overlaps_any_panel(tmp_path):
    # Arrange
    import figrecipe as fr

    r0, r1 = _two_source_recipes(tmp_path)
    fig, _axes = fr.compose(
        layout=(1, 2),
        sources={(0, 0): r0, (0, 1): r1},
        caption=_COMPOSED_CAPTION,
    )
    mpl_fig = fig._fig if hasattr(fig, "_fig") else fig
    mpl_fig.canvas.draw()
    renderer = mpl_fig.canvas.get_renderer()
    inv = mpl_fig.transFigure.inverted()
    axes_rects = [
        (
            ax.get_position().x0,
            ax.get_position().y0,
            ax.get_position().x1,
            ax.get_position().y1,
        )
        for ax in mpl_fig.axes
        if ax.get_visible()
    ]
    text_rects = [
        (
            ext.x0,
            ext.y0,
            ext.x1,
            ext.y1,
        )
        for t in mpl_fig.texts
        for ext in [t.get_window_extent(renderer).transformed(inv)]
    ]

    # Act
    any_overlap = any(_rects_overlap(tr, ar) for tr in text_rects for ar in axes_rects)

    # Assert
    assert not any_overlap
    plt.close(mpl_fig)


def test_composed_caption_grows_figure_height(tmp_path):
    # Arrange
    import figrecipe as fr

    r0, r1 = _two_source_recipes(tmp_path)
    plain, _a = fr.compose(layout=(1, 2), sources={(0, 0): r0, (0, 1): r1})
    plain_mpl = plain._fig if hasattr(plain, "_fig") else plain
    height_plain = plain_mpl.get_size_inches()[1]
    plt.close(plain_mpl)

    # Act
    captioned, _b = fr.compose(
        layout=(1, 2),
        sources={(0, 0): r0, (0, 1): r1},
        caption=_COMPOSED_CAPTION,
    )
    captioned_mpl = captioned._fig if hasattr(captioned, "_fig") else captioned
    height_captioned = captioned_mpl.get_size_inches()[1]

    # Assert
    assert height_captioned > height_plain
    plt.close(captioned_mpl)


def _compose_mm_panels(tmp_path, **keywords):
    import figrecipe as fr

    left, right = _two_source_recipes(tmp_path)
    sources = {
        left: {"xy_mm": (10, 12), "size_mm": (45, 32)},
        right: {"xy_mm": (65, 12), "size_mm": (45, 32)},
    }
    figure, _ = fr.compose(sources=sources, canvas_size_mm=(120, 52), **keywords)
    return figure


def _panel_positions_before_and_after_replay(figure, tmp_path):
    import figrecipe as fr

    output = tmp_path / "captioned.png"
    fr.save(figure, output, validate=False, verbose=False)
    replay, _ = fr.reproduce(output.with_suffix(".yaml"))
    original_positions = [
        value for axis in figure.fig.axes for value in axis.get_position().bounds
    ]
    replayed_positions = [
        value for axis in replay.fig.axes for value in axis.get_position().bounds
    ]
    plt.close(figure.fig)
    plt.close(replay.fig)
    return original_positions, replayed_positions


def test_mm_composed_bottom_caption_keeps_panel_geometry_after_replay(tmp_path):
    # Arrange
    figure = _compose_mm_panels(
        tmp_path, caption="Synthetic traces.", panel_captions=["Left", "Right"]
    )
    # Act
    original_positions, replayed_positions = _panel_positions_before_and_after_replay(
        figure, tmp_path
    )
    # Assert
    assert replayed_positions == pytest.approx(original_positions)


def test_mm_composed_top_caption_keeps_panel_geometry_after_replay(tmp_path):
    # Arrange
    import figrecipe as fr

    figure = _compose_mm_panels(tmp_path)
    fr.add_figure_caption(figure, "Synthetic traces.", position="top")
    # Act
    original_positions, replayed_positions = _panel_positions_before_and_after_replay(
        figure, tmp_path
    )
    # Assert
    assert replayed_positions == pytest.approx(original_positions)


def _axes_sizes_inches(figure):
    figure.canvas.draw()
    width, height = figure.get_size_inches()
    return [
        size
        for ax in figure.axes
        for size in (ax.get_position().width * width, ax.get_position().height * height)
    ]


def test_mm_caption_preserves_scatter_histogram_panel_sizes(tmp_path):
    # Arrange
    import figrecipe as fr

    source, ax = fr.subplots()
    rng = np.random.default_rng(42)
    ax.stx_scatter_hist(rng.normal(size=100), rng.normal(size=100))
    recipe = tmp_path / "source.yaml"
    fr.save(source, recipe, validate=False, verbose=False)
    figure, _ = fr.compose(
        sources={recipe: {"xy_mm": (10, 10), "size_mm": (65, 51)}},
        canvas_size_mm=(85, 70),
    )
    original_sizes = _axes_sizes_inches(figure.fig)

    # Act
    fr.add_figure_caption(figure, "Synthetic point distribution.")
    output = tmp_path / "with_caption.png"
    fr.save(figure, output, validate=False, verbose=False)
    replay, _ = fr.reproduce(output.with_suffix(".yaml"))
    captioned_sizes = _axes_sizes_inches(figure.fig)
    replayed_sizes = _axes_sizes_inches(replay.fig)
    for opened in (source, figure, replay):
        plt.close(opened.fig)

    # Assert
    assert captioned_sizes + replayed_sizes == pytest.approx(original_sizes * 2)


@pytest.mark.parametrize(
    "plot_method, x, y",
    [
        pytest.param("plot", [0, 1, 2], [2, 0, 5], id="line"),
        pytest.param(
            "stx_scatter_hist", [0, 1, 2, 3, 5], [2, 0, 5, 1, 3], id="scatter_hist"
        ),
    ],
)
def test_panel_caption_clears_rendered_title_on_save_and_replay(
    tmp_path, plot_method, x, y
):
    # Arrange
    import figrecipe as fr

    source, ax = fr.subplots()
    getattr(ax, plot_method)(x, y)
    ax.set_title("A two-line\nplot title")
    recipe = tmp_path / "source.yaml"
    fr.save(source, recipe, validate=False, verbose=False)
    plt.close(source.fig)

    # Act
    figure, _ = fr.compose(
        sources={recipe: {"xy_mm": (10, 18), "size_mm": (60, 40)}},
        canvas_size_mm=(80, 75),
        caption="Figure caption.",
        panel_captions=["Panel caption"],
    )
    output = tmp_path / "captioned.png"
    fr.save(figure, output, validate=False, verbose=False)
    replay, _ = fr.reproduce(output.with_suffix(".yaml"))

    # Assert
    gaps = []
    for composed in (figure, replay):
        mpl_fig = composed.fig
        mpl_fig.canvas.draw()
        renderer = mpl_fig.canvas.get_renderer()
        title = next(ax.title for ax in mpl_fig.axes if ax.get_title())
        caption = next(t for t in mpl_fig.texts if t.get_text() == "(A) Panel caption")
        gaps.append(
            caption.get_window_extent(renderer).y0
            - title.get_window_extent(renderer).y1
        )
        plt.close(mpl_fig)
    assert min(gaps) > 0
