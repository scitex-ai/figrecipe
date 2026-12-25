#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalization utilities for figrecipe styles."""

from typing import Any, Dict

from matplotlib.axes import Axes

from ._fonts import font_family_chain


def finalize_ticks(ax: Axes) -> None:
    """
    Apply deferred tick configuration after all plotting is done.

    This function applies the n_ticks setting stored by apply_style_mm(),
    but only to numeric axes (not categorical). Skips pie charts and other
    plot types that should have hidden axes.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        The axes to finalize.
    """
    from matplotlib.patches import Wedge
    from matplotlib.ticker import FixedLocator, MaxNLocator

    try:
        from matplotlib.category import StrCategoryLocator
    except ImportError:
        StrCategoryLocator = None  # older matplotlib

    # Skip pie charts - they should have no ticks
    has_pie = any(isinstance(p, Wedge) for p in ax.patches)
    if has_pie:
        return

    # Get tick count preferences (new format: min/max)
    n_ticks_min = getattr(ax, "_figrecipe_n_ticks_min", None)
    n_ticks_max = getattr(ax, "_figrecipe_n_ticks_max", None)

    if n_ticks_min is None and n_ticks_max is None:
        return

    # Default values - minimum 3 ticks required
    n_ticks_min = max(3, n_ticks_min or 3)
    n_ticks_max = max(n_ticks_min, n_ticks_max or 4)

    nbins = n_ticks_max

    def _is_numeric_label(lbl: str) -> bool:
        """Check if a tick label represents a numeric value."""
        if not lbl:
            return True
        stripped = lbl.replace(".", "").replace("-", "").replace("+", "")
        stripped = stripped.replace("−", "")  # Unicode minus sign
        stripped = stripped.replace("e", "").replace("E", "")
        return stripped.isdigit() or stripped == ""

    _fixed_types = (FixedLocator,)
    if StrCategoryLocator is not None:
        _fixed_types = _fixed_types + (StrCategoryLocator,)

    for axis, labels in (
        (ax.xaxis, ax.get_xticklabels()),
        (ax.yaxis, ax.get_yticklabels()),
    ):
        if isinstance(axis.get_major_locator(), _fixed_types):
            continue  # explicit ticks or a categorical axis
        if axis.get_scale() == "log":
            # Log tick labels ("$10^{2}$") are not plain numbers, so the
            # categorical check below would skip them and leave matplotlib's
            # size-dependent LogLocator: the same panel then showed different
            # decades whenever it was drawn at another size (compose).
            _finalize_log_axis(axis, n_ticks_min, n_ticks_max)
            continue
        is_categorical = any(not _is_numeric_label(t.get_text()) for t in labels)
        if not is_categorical:
            axis.set_major_locator(MaxNLocator(nbins=nbins, min_n_ticks=n_ticks_min))


def _finalize_log_axis(axis, n_ticks_min: int, n_ticks_max: int) -> None:
    """Size-independent log ticks: at most ``n_ticks_max`` labelled majors.

    Over several decades the majors are every k-th decade (k chosen by
    ``LogLocator(numticks=...)`` from the view limits only). When the view
    spans too few decades to give ``n_ticks_min`` decade ticks, majors fall
    on 1-2-5 multiples instead, labelled, so short log axes still read.
    """
    import math

    from matplotlib.ticker import LogFormatterSciNotation, LogLocator

    lo, hi = sorted(axis.get_view_interval())
    if lo <= 0 or hi <= 0:
        return  # degenerate log view; leave matplotlib's choice
    base = getattr(axis.get_transform(), "base", 10.0)
    decades = math.log(hi / lo, base)
    if decades + 1 >= n_ticks_min:
        axis.set_major_locator(LogLocator(base=base, numticks=n_ticks_max))
        axis.set_major_formatter(LogFormatterSciNotation(base=base))
    else:
        axis.set_major_locator(
            LogLocator(base=base, subs=(1.0, 2.0, 5.0), numticks=n_ticks_max + 2)
        )
        axis.set_major_formatter(
            LogFormatterSciNotation(base=base, labelOnlyBase=False)
        )


def finalize_special_plots(ax: Axes, style: Dict[str, Any] = None) -> None:
    """
    Finalize axes visibility for special plot types (pie, imshow, etc.).

    This should be called after all plotting is done, before saving.
    It handles plot types that need axes/ticks hidden, and applies
    edge styling to bar/histogram plots.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        The axes to finalize.
    style : dict, optional
        Style dictionary. If None, uses defaults.
    """
    from matplotlib.image import AxesImage
    from matplotlib.patches import Rectangle, Wedge

    from .._utils._units import mm_to_pt

    if style is None:
        style = {}

    # Check for pie chart first (before bar styling)
    has_pie = any(isinstance(p, Wedge) for p in ax.patches)

    # Apply bar/histogram edge styling (only if not a pie chart)
    if not has_pie:
        edge_lw = mm_to_pt(style.get("barplot_edge_mm", 0.2))
        for patch in ax.patches:
            # A bar lies in data coordinates; axhspan and axvspan do not.
            in_data = patch.get_data_transform() == ax.transData
            if in_data and isinstance(patch, Rectangle):
                patch.set_linewidth(edge_lw)
                patch.set_edgecolor("black")
    if has_pie:
        show_axes = style.get("pie_show_axes", False)
        text_pt = style.get("pie_text_pt", 6)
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
            # Clear tick LOCATIONS only. set_xticklabels([]) would additionally
            # pin a NullFormatter on the axis, permanently blanking any tick the
            # author sets later -- the irreversible-suppression bug.
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_xlabel("")
            ax.set_ylabel("")
            for spine in ax.spines.values():
                spine.set_visible(False)

    # Check for imshow/matshow (has AxesImage)
    has_image = any(isinstance(c, AxesImage) for c in ax.get_children())
    if has_image:
        from matplotlib.ticker import FixedLocator

        xlabel = ax.get_xlabel()
        ylabel = ax.get_ylabel()
        is_specgram = xlabel or ylabel

        # A FixedLocator on an axis means the user explicitly pinned tick
        # positions (set_xticks(...), or set_xticklabels(...) which installs
        # a FixedLocator as a side effect) — never silently wipe those, the
        # same "is this axis already explicit?" check finalize_ticks() above
        # already applies via its own _fixed_types guard. Without this, an
        # imshow axis with no x/y label (the common case: no set_xyt call)
        # had its explicit ticks/labels unconditionally cleared here even
        # though nothing downstream ever restores them.
        x_is_fixed = isinstance(ax.xaxis.get_major_locator(), FixedLocator)
        y_is_fixed = isinstance(ax.yaxis.get_major_locator(), FixedLocator)

        if not is_specgram:
            show_axes = style.get("imshow_show_axes", False)
            if not show_axes:
                # Clear tick LOCATIONS only -- set_xticklabels([]) would pin a
                # NullFormatter, so an author who set ticks after save (or on
                # replay) would draw blanks with no way to recover them.
                if not x_is_fixed:
                    ax.set_xticks([])
                if not y_is_fixed:
                    ax.set_yticks([])
                if not x_is_fixed and not y_is_fixed:
                    for spine in ax.spines.values():
                        spine.set_visible(False)


__all__ = ["finalize_ticks", "finalize_special_plots"]

# EOF
