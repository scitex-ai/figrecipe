#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks measured on a drawn figure, for ``_figure_warnings``.

Each check returns the plain sentences to report, or an empty list. None of
them looks at what the caller asked for, only at what matplotlib drew.
"""

import re
import unicodedata
from typing import Any, List, Tuple

import numpy as np

_MATH = re.compile(r"(?<!\\)\$.*?(?<!\\)\$", re.S)
#: Unicode categories that draw nothing: controls, format marks, spaces.
_UNDRAWN = {"Cc", "Cf", "Zs", "Zl", "Zp"}


def missing_glyphs(mpl_fig: Any) -> List[str]:
    """Name the characters that none of a text's own fonts has.

    Reads the character tables of the fonts matplotlib falls back through, one
    text at a time. Its own "Glyph missing" warning is no use here: it comes
    once per text, so an earlier draw or save has already spent it.
    """
    from matplotlib.text import Text

    chars = set()
    for text in mpl_fig.findobj(Text):
        shown = text.get_text() if text.get_visible() else ""
        if text.get_parse_math():
            shown = _MATH.sub("", shown)  # mathtext brings its own fonts
        wanted = {c for c in shown if unicodedata.category(c) not in _UNDRAWN}
        if wanted:
            chars |= wanted - _characters(text.get_fontproperties())
    if not chars:
        return []
    found = sorted(chars)
    names = ", ".join(f"{c!r} (U+{ord(c):04X})" for c in found[:5])
    more = f" and {len(found) - 5} more" if len(found) > 5 else ""
    return [
        f"No installed font has the character {names}{more}: empty boxes are drawn "
        "instead. Install a font that has it, or reword the text."
    ]


def _characters(font: Any) -> set:
    """Every character that the fonts of ``font`` can draw between them."""
    from matplotlib.font_manager import findfont, get_font

    known = set()
    for family in font.get_family():
        one = font.copy()
        one.set_family(family)
        try:
            path = findfont(one, fallback_to_default=False)
        except ValueError:
            continue  # not installed; matplotlib skips it too
        known.update(map(chr, get_font(path).get_charmap()))
    if not known:
        known.update(map(chr, get_font(findfont(font)).get_charmap()))
    return known


def marks_outside_axes(ax: Any) -> List[str]:
    """Unclipped marks whose data lie beyond the axes."""
    from ..styles._clipping import reaches_past_axes

    if ax.name != "rectilinear" or not ax.get_visible():
        return []
    marks = [*ax.lines, *ax.patches, *ax.collections, *ax.images]
    outside = [m for m in marks if not m.get_clip_on() and reaches_past_axes(m, ax)]
    if not outside:
        return []
    count = "One mark is" if len(outside) == 1 else f"{len(outside)} marks are"
    return [
        f"{count} drawn beyond the axes. Widen xlim or ylim to include the data, or "
        "leave clip_on out so that they end at the axes."
    ]


def tick_labels_overlap(ax: Any) -> List[str]:
    """Neighbouring tick labels of one axis that are drawn over each other."""
    if ax.name != "rectilinear" or not ax.get_visible():
        return []
    renderer = ax.figure._get_renderer()
    messages = []
    for name, room in (("x", "wider"), ("y", "taller")):
        axis = getattr(ax, f"{name}axis")
        if not axis.get_visible():
            continue
        lo, hi = sorted(axis.get_view_interval())
        slack = 1e-9 * (hi - lo)
        shown = []
        for tick in axis.get_major_ticks():
            for label in (tick.label1, tick.label2):
                if (
                    lo - slack <= tick.get_loc() <= hi + slack
                    and tick.get_visible()
                    and label.get_visible()
                    and label.get_text().strip()
                ):
                    shown.append((label is tick.label2, tick.get_loc(), label))
        shown.sort(key=lambda item: item[:2])
        labels = [(side, label, _outline(label, renderer)) for side, _, label in shown]
        clashes = [
            (a.get_text(), b.get_text())
            for (side_a, a, box_a), (side_b, b, box_b) in zip(labels, labels[1:])
            if side_a == side_b and _intersect(box_a, box_b)
        ]
        if clashes:
            first, second = clashes[0]
            messages.append(
                f"The {name} tick labels are drawn over each other, e.g. {first!r} "
                f"and {second!r}. Make the figure {room}, or show fewer or shorter "
                "labels."
            )
    return messages


def _outline(label: Any, renderer: Any) -> np.ndarray:
    """The four corners of a label's own (possibly turned) box, in pixels."""
    from matplotlib.text import Text

    flat = Text(0, 0, label.get_text(), fontproperties=label.get_fontproperties())
    flat.set_figure(label.figure)
    size = flat.get_window_extent(renderer)
    drawn = label.get_window_extent(renderer)
    centre = ((drawn.x0 + drawn.x1) / 2, (drawn.y0 + drawn.y1) / 2)
    # A hair smaller, so that boxes which only touch do not count.
    w, h = 0.48 * size.width, 0.48 * size.height
    angle = np.deg2rad(label.get_rotation())
    turn = np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
    return np.array([(-w, -h), (w, -h), (w, h), (-w, h)]) @ turn + centre


def _intersect(a: np.ndarray, b: np.ndarray) -> bool:
    """Whether two convex quadrilaterals overlap (separating axis test)."""

    def span(box: np.ndarray, normal: np.ndarray) -> Tuple[float, float]:
        along = box @ normal
        return along.min(), along.max()

    for box in (a, b):
        for i in range(2):
            edge = box[i + 1] - box[i]
            normal = np.array([-edge[1], edge[0]])
            (a0, a1), (b0, b1) = span(a, normal), span(b, normal)
            if a1 <= b0 or b1 <= a0:
                return False
    return True


__all__ = [
    "marks_outside_axes",
    "missing_glyphs",
    "tick_labels_overlap",
]

# EOF
