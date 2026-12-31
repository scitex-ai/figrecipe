#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plot-specific style application for figrecipe."""

import warnings
from typing import Any, Dict, Optional

from matplotlib.axes import Axes

from .._utils._units import mm_to_pt
from ._fonts import font_family_chain


def apply_boxplot_style(
    ax: Axes,
    style: Optional[Dict[str, Any]],
    result: Optional[Dict[str, list]] = None,
) -> None:
    """Apply boxplot line width styling to existing boxplot elements.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing boxplot elements.
    style : dict
        Style dictionary with boxplot_* keys.
    result : dict, optional
        Artists returned by boxplot. Remember their roles for later restyling.
    """
    from matplotlib.patches import PathPatch

    if result is not None:
        for part, artists in result.items():
            for artist in artists:
                artist._figrecipe_boxplot_part = part
        children = (artist for artists in result.values() for artist in artists)
    else:
        children = iter(ax.get_children())

    if style is None:
        return

    edge_color = style.get("boxplot_edge_color", "black")
    widths = {
        "boxes": mm_to_pt(style.get("boxplot_line_mm", 0.2)),
        "whiskers": mm_to_pt(style.get("boxplot_whisker_mm", 0.2)),
        "caps": mm_to_pt(style.get("boxplot_cap_mm", 0.2)),
        "medians": mm_to_pt(style.get("boxplot_median_mm", 0.2)),
        "fliers": mm_to_pt(style.get("boxplot_flier_edge_mm", 0.2)),
    }
    for child in children:
        part = getattr(child, "_figrecipe_boxplot_part", None)
        if part not in widths:
            continue
        if part == "fliers":
            child.set_markeredgewidth(widths[part])
            child.set_markeredgecolor(edge_color)
        elif part == "boxes":
            # The preset styles filled boxes. Keep native line-only boxprops.
            if isinstance(child, PathPatch):
                child.set_linewidth(widths[part])
                child.set_edgecolor(edge_color)
        else:
            child.set_linewidth(widths[part])
            color = (
                style.get("boxplot_median_color", "black")
                if part == "medians"
                else edge_color
            )
            child.set_color(color)


def apply_violinplot_style(ax: Axes, style: Dict[str, Any]) -> None:
    """Apply violinplot line width styling to existing violinplot elements.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing violinplot elements.
    style : dict
        Style dictionary with violinplot_* keys.
    """
    from matplotlib.collections import LineCollection, PolyCollection

    body_lw = mm_to_pt(style.get("violinplot_line_mm", 0.2))
    whisker_lw = mm_to_pt(style.get("violinplot_whisker_mm", 0.2))

    for child in ax.get_children():
        if isinstance(child, PolyCollection):
            child.set_linewidth(body_lw)
        elif isinstance(child, LineCollection):
            child.set_linewidth(whisker_lw)


def apply_barplot_style(ax: Axes, style: Dict[str, Any]) -> None:
    """Apply barplot edge styling to existing bar elements.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing bar elements.
    style : dict
        Style dictionary with barplot_* keys.
    """
    from matplotlib.patches import Rectangle

    edge_lw = mm_to_pt(style.get("barplot_edge_mm", 0.2))

    for patch in ax.patches:
        if isinstance(patch, Rectangle):
            patch.set_linewidth(edge_lw)
            patch.set_edgecolor("black")


def apply_histogram_style(ax: Axes, style: Dict[str, Any]) -> None:
    """Apply histogram edge styling to existing histogram elements.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing histogram elements.
    style : dict
        Style dictionary with histogram_* keys.
    """
    from matplotlib.patches import Rectangle

    edge_lw = mm_to_pt(style.get("histogram_edge_mm", 0.2))

    for patch in ax.patches:
        if isinstance(patch, Rectangle):
            patch.set_linewidth(edge_lw)
            patch.set_edgecolor("black")


def apply_pie_style(ax: Axes, style: Dict[str, Any]) -> None:
    """Apply pie chart styling to existing pie elements.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing pie chart elements.
    style : dict
        Style dictionary with pie_* keys.
    """
    from matplotlib.patches import Wedge

    has_pie = any(isinstance(p, Wedge) for p in ax.patches)
    if not has_pie:
        return

    text_pt = style.get("pie_text_pt", 6)
    show_axes = style.get("pie_show_axes", False)
    # 円グラフだけが全テキストの family を1つに固定していたため、
    # rcParams 側のフォールバック鎖が捨てられ、日本語が豆腐になっていた。
    # matplotlib はグリフ単位で鎖をたどるので、鎖のまま渡す。
    # (operator 報告 2026-09-02: 円グラフのテキストだけが表示されない)
    font_family = font_family_chain(style.get("font_family", "Arial"))

    for text in ax.texts:
        transform = text.get_transform()
        if transform == ax.transAxes:
            x, y = text.get_position()
            if y > 1.0 or y < 0.0:
                continue
        text.set_fontsize(text_pt)
        text.set_fontfamily(font_family)

    if not show_axes:
        # set_xticks([]) alone clears ticks AND labels, reversibly. Adding
        # set_xticklabels([]) would pin a NullFormatter on the axis and blank
        # every tick set afterwards -- see apply_imshow_axes_visibility below.
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)


def apply_imshow_axes_visibility(ax: Axes, show_axes: bool, show_labels: bool) -> None:
    """Hide imshow ticks / spines / labels per the imshow style flags.

    This is the SINGLE source of truth for imshow axis-chrome suppression.
    It is called unconditionally for ``imshow`` (by function/call name) from
    BOTH the live wrapper (``imshow_plot``) and the recipe replay handler so
    the saved figure and its reproduction suppress ticks identically. It must
    NOT carry the ``is_specgram`` (has-label) heuristic: the live wrapper
    never had it, so adding it here would desync save vs. reproduce -- exactly
    the bug where a labelled ``imshow`` reproduced with extra numeric ticks.

    Suppression must stay REVERSIBLE. ``set_xticks([])`` alone already clears
    both the ticks and their labels, and a later ``ax.set_xticks([...])``
    restores them. The additional ``set_xticklabels([])`` this used to call was
    not just redundant -- it pinned a ``NullFormatter`` on the axis, so every
    tick the caller set afterwards rendered BLANK. A heatmap whose axes carry
    physical meaning (a time-by-frequency map) therefore lost its numbers with
    no warning and no way to get them back, which contradicts the readable-
    heatmap rule in the six-stat doctrine skill. Suppress by clearing the tick
    locations only; never install a formatter.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing the imshow image.
    show_axes : bool
        If False, hide ticks, tick labels, and spines.
    show_labels : bool
        If False, clear the x/y axis labels.
    """
    if not show_axes:
        _warn_if_discarding_author_ticks(ax)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    if not show_labels:
        ax.set_xlabel("")
        ax.set_ylabel("")


def _warn_if_discarding_author_ticks(ax: Axes) -> None:
    """Warn before suppression throws away ticks the author explicitly pinned.

    A styler that silently drops what an author asked for produces a figure that
    is wrong in the picture but right in every object-level assertion -- which is
    how a heatmap once reached human review with its frequency axis blank. If we
    are about to discard an explicit choice, say which axis and how to keep it.

    A ``FixedLocator`` is matplotlib's fingerprint of an explicit
    ``set_xticks(...)``; the default locator is a computed one.
    """
    from matplotlib.ticker import FixedLocator

    pinned = [
        name
        for name, axis in (("x", ax.xaxis), ("y", ax.yaxis))
        if isinstance(axis.get_major_locator(), FixedLocator)
    ]
    if not pinned:
        return

    warnings.warn(
        f"figrecipe: imshow styling is hiding the {'/'.join(pinned)} tick(s) you "
        "set explicitly, because imshow_show_axes is False. If these axes carry "
        "physical meaning (a time-by-frequency map), the numbers are the content "
        "-- keep them with imshow_show_axes=True in your style.",
        UserWarning,
        stacklevel=3,
    )


def apply_matrix_style(ax: Axes, style: Dict[str, Any]) -> None:
    """Apply imshow/matshow/spy styling (hide axes if configured).

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Target axes containing matrix plot elements.
    style : dict
        Style dictionary with imshow_*, matshow_*, spy_* keys.
    """
    from matplotlib.image import AxesImage

    has_image = any(isinstance(c, AxesImage) for c in ax.get_children())
    if not has_image:
        return

    # Check if this is specgram (has xlabel or ylabel)
    # Specgram typically has "Time" and "Frequency" labels
    xlabel = ax.get_xlabel()
    ylabel = ax.get_ylabel()
    is_specgram = bool(xlabel or ylabel)

    # Don't hide axes for specgram - it needs visible ticks
    if is_specgram:
        return

    apply_imshow_axes_visibility(
        ax,
        style.get("imshow_show_axes", True),
        style.get("imshow_show_labels", True),
    )


__all__ = [
    "apply_boxplot_style",
    "apply_violinplot_style",
    "apply_barplot_style",
    "apply_histogram_style",
    "apply_pie_style",
    "apply_matrix_style",
    "apply_imshow_axes_visibility",
]

# EOF
