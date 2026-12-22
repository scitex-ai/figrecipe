#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Warnings about a finished figure that its author should pass on or act on.

``figure_warnings(fig)`` measures the drawn figure and returns a list of
``{"code": ..., "message": ...}``; an empty list means nothing was found. The
plot tools return it as ``warnings`` next to ``image_path``.

THE CODES ARE A STABLE INTERFACE: other programs branch on them. Never rename
or reuse one; the message is prose for people and may be reworded.

``bar_axis_not_zero``
    The value axis of a bar chart leaves out the bars' base, usually zero, so
    the drawn lengths no longer show the values' ratio.
"""

from typing import Any, Dict, List

BAR_AXIS_NOT_ZERO = "bar_axis_not_zero"


def figure_warnings(fig: Any) -> List[Dict[str, str]]:
    """Every warning for ``fig`` (a figrecipe or matplotlib figure), in order."""
    mpl_fig = getattr(fig, "_fig", fig)
    messages = []
    for ax in mpl_fig.get_axes():
        message = _bar_axis_not_zero(ax)
        if message and message not in messages:
            messages.append(message)
    return [{"code": BAR_AXIS_NOT_ZERO, "message": m} for m in messages]


def _number(value: float) -> str:
    return repr(float(f"{value:.6g}"))


def _bar_axis_not_zero(ax: Any) -> str:
    """The warning for one axes, or ``""``."""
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
            return (
                f"The {name} axis {where}, not {base_text}: bar lengths overstate "
                "the differences. Say so next to the chart, or use a line chart."
            )
    return ""


__all__ = ["BAR_AXIS_NOT_ZERO", "figure_warnings"]

# EOF
