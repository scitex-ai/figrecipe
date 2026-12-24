#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep the names of the axes on the page of an edited figure.

A new figure has a page that fits its empty axes. A name that comes later, with
the first plot or typed into the pane, stood beyond the edge and was cut. The
page grows by what is missing. The axes keep their size and place in mm, so the
figure does not change otherwise.
"""

from typing import Any, Tuple

from .._utils._axes_titles import axes_title_texts
from .._utils._units import inch_to_mm, mm_to_inch

#: Free space beside a name that reached the edge.
_PAD_MM = 1.0
#: A name may stick out this far without a change: the soft edge of a letter.
_SLACK_MM = 0.15
#: At most this much on one side, however long the text is.
_MOST_MM = 100.0


def _missing(fig: Any) -> Tuple[float, float, float, float]:
    """What the names need beyond the page: left, bottom, right, top, in inches."""
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    width, height = fig.bbox.width, fig.bbox.height
    out = [0.0, 0.0, 0.0, 0.0]
    for ax in fig.axes:
        if not (ax.get_visible() and ax.axison):
            continue
        # An axis: its name, the labels of the ticks in view, and "1e6" beside them.
        boxes = [axis.get_tightbbox(renderer) for axis in (ax.xaxis, ax.yaxis)]
        titles = [t for t in axes_title_texts(ax) if t.get_visible() and t.get_text()]
        boxes += [title.get_window_extent(renderer) for title in titles]
        for box in filter(None, boxes):
            over = (-box.x0, -box.y0, box.x1 - width, box.y1 - height)
            out = [max(a, b / fig.dpi) for a, b in zip(out, over)]
    slack, pad, most = (mm_to_inch(v) for v in (_SLACK_MM, _PAD_MM, _MOST_MM))
    return tuple(min(v + pad, most) if v > slack else 0.0 for v in out)


def keep_names_on_page(fig: Any) -> bool:
    """Grow the page until every axis name, tick and title is on it.

    ``fig``: a RecordingFigure or a matplotlib figure without a layout engine.
    Returns whether the page changed.
    """
    mpl_fig = getattr(fig, "_fig", fig)
    left, bottom, right, top = _missing(mpl_fig)
    if not any((left, bottom, right, top)):
        return False
    old_w, old_h = (float(v) for v in mpl_fig.get_size_inches())
    new_w, new_h = old_w + left + right, old_h + bottom + top

    def place(x: float, y: float) -> Tuple[float, float]:
        return (x * old_w + left) / new_w, (y * old_h + bottom) / new_h

    boxes = [(ax, ax.get_position().bounds) for ax in mpl_fig.axes]
    mpl_fig.set_size_inches(new_w, new_h)
    for ax, (x, y, w, h) in boxes:
        ax.set_position([*place(x, y), w * old_w / new_w, h * old_h / new_h])

    params = mpl_fig.subplotpars
    x0, y0 = place(params.left, params.bottom)
    x1, y1 = place(params.right, params.top)
    params.update(left=x0, bottom=y0, right=x1, top=y1)

    # Texts of the figure itself, live and recorded, move with the axes.
    ours = [t for t in mpl_fig.texts if t.get_transform() == mpl_fig.transFigure]
    whole = (mpl_fig._suptitle, mpl_fig._supxlabel, mpl_fig._supylabel)
    for text in {id(t): t for t in (*ours, *whole) if t is not None}.values():
        text.set_position(place(*text.get_position()))
    record = getattr(fig, "record", None)
    if record is not None:
        record.figsize = (new_w, new_h)
        if record.layout is not None:
            record.layout.update(left=x0, bottom=y0, right=x1, top=y1)
        for entry in record.figure_texts:
            if "transform" not in entry.get("kwargs", {}):
                entry["x"], entry["y"] = place(entry["x"], entry["y"])
        margins = getattr(record, "mm_layout", None)
        grown = {"left": left, "bottom": bottom, "right": right, "top": top}
        for side, inches in grown.items():
            key = f"margin_{side}_mm"
            if isinstance(margins, dict) and key in margins:
                margins[key] += inch_to_mm(inches)
    return True


__all__ = ["keep_names_on_page"]

# EOF
