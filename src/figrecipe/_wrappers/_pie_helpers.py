#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pie chart helper functions for SCITEX styling."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.axes import Axes


def apply_pie_wedgeprops(kwargs: dict, pie_style: dict) -> dict:
    """Apply wedge properties to pie kwargs."""
    from .._utils._units import mm_to_pt

    edge_color = pie_style.get("edge_color", "black")
    edge_mm = pie_style.get("edge_mm", 0.2)
    edge_lw = mm_to_pt(edge_mm)

    if "wedgeprops" not in kwargs:
        kwargs["wedgeprops"] = {"edgecolor": edge_color, "linewidth": edge_lw}
    elif "edgecolor" not in kwargs.get("wedgeprops", {}):
        kwargs["wedgeprops"]["edgecolor"] = edge_color
        kwargs["wedgeprops"]["linewidth"] = edge_lw

    return kwargs


#: Recipe key under which a callable ``autopct`` is stored as its output labels.
AUTOPCT_TEXTS_KEY = "autopct_texts"


class RecordedAutopct:
    """A callable ``autopct`` that remembers the label it returned per wedge.

    A function cannot be written into a recipe, and recording its ``repr``
    would make replay draw different labels. matplotlib calls ``autopct`` once
    per wedge, in wedge order, so the labels it produced ARE the faithful
    record: the recipe stores them and replay draws exactly those strings.
    """

    def __init__(self, func):
        self.func = func
        self.texts = []

    def __call__(self, pct):
        text = self.func(pct)
        self.texts.append(str(text))
        return text

    def __figrecipe_recipe_value__(self) -> dict:
        return {AUTOPCT_TEXTS_KEY: list(self.texts)}


def autopct_from_recipe(value):
    """Turn a recorded ``{"autopct_texts": [...]}`` back into an ``autopct``.

    Returns a callable that yields the recorded labels in wedge order (an
    empty label for any wedge beyond the recorded ones), or ``value``
    unchanged when it is not such a record.
    """
    if not (isinstance(value, dict) and AUTOPCT_TEXTS_KEY in value):
        return value
    import itertools

    texts = [str(t) for t in value[AUTOPCT_TEXTS_KEY]]
    position = itertools.count()

    def replay_autopct(_pct):
        i = next(position)
        return texts[i] if i < len(texts) else ""

    return replay_autopct


def apply_pie_autopct(kwargs: dict, pie_style: dict) -> dict:
    """Prepare ``autopct``: style opt-in default, and recordable callables.

    No percentage labels are added unless the caller passes ``autopct`` or the
    active style sets ``pie.autopct`` (SCITEX does not). A callable ``autopct``
    is wrapped in :class:`RecordedAutopct` so the recipe stores the labels it
    drew.
    """
    if "autopct" not in kwargs:
        autopct = pie_style.get("autopct")
        if autopct:
            kwargs["autopct"] = autopct
    autopct = kwargs.get("autopct")
    if callable(autopct) and not isinstance(autopct, RecordedAutopct):
        kwargs["autopct"] = RecordedAutopct(autopct)
    return kwargs


def apply_pie_text_style(ax: "Axes", pie_style: dict, style) -> None:
    """Apply text styling to pie chart."""
    from ..styles._style_applier import check_font

    text_pt = pie_style.get("text_pt", 6)
    font_family = check_font(style.get("fonts", {}).get("family", "Arial"))

    # Get text color from rcParams for dark mode support
    import matplotlib.pyplot as mpl_plt

    text_color = mpl_plt.rcParams.get("text.color", "black")

    for text in ax.texts:
        text.set_fontsize(text_pt)
        text.set_fontfamily(font_family)
        text.set_color(text_color)


def apply_pie_axes_visibility(ax: "Axes", pie_style: dict) -> None:
    """Apply axes visibility settings for pie chart.

    Mirrors ``styles._plot_styles.apply_pie_style``, which suppresses the same
    chrome from the style layer. Keep the two in step: this copy kept blanking
    labels for two releases after that one stopped.
    """
    show_axes = pie_style.get("show_axes", False)
    if not show_axes:
        # set_xticks([]) alone clears ticks AND labels, reversibly. Adding
        # set_xticklabels([]) would pin a NullFormatter on the axis, blanking
        # every tick the author sets afterwards -- through any handle, with no
        # way to undo it.
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)


__all__ = [
    "AUTOPCT_TEXTS_KEY",
    "RecordedAutopct",
    "autopct_from_recipe",
    "apply_pie_wedgeprops",
    "apply_pie_autopct",
    "apply_pie_text_style",
    "apply_pie_axes_visibility",
]

# EOF
