#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Warnings about a finished figure that its author should pass on or act on.

``figure_warnings(fig)`` measures the drawn figure and returns a list of
``{"code": ..., "message": ...}``; an empty list means nothing was found. The
plot tools return it as ``warnings`` next to ``image_path``.

THE CODES ARE A STABLE INTERFACE: other programs branch on them. Never rename
or reuse one; the message is prose for people and may be reworded.

``marks_outside_axes``
    Marks are drawn beyond the axes, over tick labels or neighbouring panels.
``tick_labels_overlap``
    Neighbouring tick labels of one axis are drawn over each other.
``bar_axis_not_zero``
    The value axis of a bar chart leaves out the bars' base, usually zero, so
    the drawn lengths no longer show the values' ratio.
``missing_glyphs``
    No installed font has a character, so an empty box is drawn for it.
"""

from typing import Any, Dict, List

MARKS_OUTSIDE_AXES = "marks_outside_axes"
TICK_LABELS_OVERLAP = "tick_labels_overlap"
BAR_AXIS_NOT_ZERO = "bar_axis_not_zero"
MISSING_GLYPHS = "missing_glyphs"

#: Every code a caller can meet, in the order they are reported.
CODES = (
    MARKS_OUTSIDE_AXES,
    TICK_LABELS_OVERLAP,
    BAR_AXIS_NOT_ZERO,
    MISSING_GLYPHS,
)


def figure_warnings(fig: Any) -> List[Dict[str, str]]:
    """Every warning for ``fig`` (a figrecipe or matplotlib figure), in order."""
    from ._rendered_checks import (
        marks_outside_axes,
        missing_glyphs,
        tick_labels_overlap,
    )

    mpl_fig = getattr(fig, "_fig", fig)
    found: Dict[str, List[str]] = {code: [] for code in CODES}
    mpl_fig.canvas.draw()  # settles limits, ticks and label places
    found[MISSING_GLYPHS] = missing_glyphs(mpl_fig)
    for ax in mpl_fig.get_axes():
        found[MARKS_OUTSIDE_AXES] += marks_outside_axes(ax)
        found[TICK_LABELS_OVERLAP] += tick_labels_overlap(ax)
        found[BAR_AXIS_NOT_ZERO] += _bar_axis_not_zero(ax)
    return [
        {"code": code, "message": message}
        for code in CODES
        for message in dict.fromkeys(found[code])  # one per sentence, in order
    ]


def _number(value: float) -> str:
    return repr(float(f"{value:.6g}"))


def _bar_axis_not_zero(ax: Any) -> List[str]:
    """The sentence for one axes, if any."""
    from matplotlib.container import BarContainer

    for bars in ax.containers:
        if not isinstance(bars, BarContainer):
            continue
        upright = bars.orientation != "horizontal"
        name = "y" if upright else "x"
        if getattr(ax, f"get_{name}scale")() == "log":
            continue  # a logarithmic axis has no zero to start from
        lo, hi = sorted(getattr(ax, f"get_{name}lim")())
        slack = 1e-9 * (hi - lo)
        for bar in bars:
            base = bar.get_y() if upright else bar.get_x()
            length = bar.get_height() if upright else bar.get_width()
            if not length:
                continue
            if base < lo - slack:
                where = f"starts at {_number(lo)}"
            elif base > hi + slack:
                where = f"ends at {_number(hi)}"
            else:
                continue
            base_text = "0" if base == 0 else f"the bars' base {_number(base)}"
            return [
                f"The {name} axis {where}, not {base_text}: bar lengths overstate "
                "the differences. Say so next to the chart, or use a line chart."
            ]
    return []


__all__ = [
    "BAR_AXIS_NOT_ZERO",
    "CODES",
    "MARKS_OUTSIDE_AXES",
    "MISSING_GLYPHS",
    "TICK_LABELS_OVERLAP",
    "figure_warnings",
]

# EOF
