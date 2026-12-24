#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""In-memory SVG export of a Diagram, with box geometry, for web embedding.

``Diagram.save("x.svg")`` crops the SVG by rasterising it and scanning the
pixels, which costs seconds on a few dozen boxes. This path crops to the
bounding box of the drawn artists instead (no raster pass), draws on a
pyplot-free Agg figure, and returns the SVG text together with every box's
rectangle in SVG user units, so a web page can lay clickable regions over
the drawing without parsing it.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, List, Tuple

from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

if TYPE_CHECKING:
    from ._core import Diagram

logger = slogging.getLogger(__name__)

__all__ = ["DiagramSVG", "diagram_to_svg"]

#: SVG user units per inch (matplotlib writes SVG in points).
_PT_PER_INCH = 72.0
_MM_PER_INCH = 25.4


@dataclass(frozen=True)
class DiagramSVG:
    """A rendered diagram: SVG text plus box rectangles in the same units.

    ``width`` and ``height`` are the SVG viewport in user units (points).
    ``boxes`` maps each box id to ``(x, y, width, height)`` with the origin
    at the top-left corner, matching SVG coordinates. ``stacks`` maps each
    stacked box (see :func:`figrecipe.diagram.render_graph`) to the ids of the
    nodes it stands for; empty when nothing was stacked.
    """

    svg: str
    width: float
    height: float
    boxes: Dict[str, Tuple[float, float, float, float]] = field(default_factory=dict)
    stacks: Dict[str, List[str]] = field(default_factory=dict)


#: ``text_as`` -> matplotlib ``svg.fonttype``
_FONTTYPE = {"path": "path", "text": "none"}


def diagram_to_svg(
    diagram: "Diagram",
    *,
    validate: bool = True,
    margin_mm: float = 2.0,
    text_as: str = "path",
) -> DiagramSVG:
    """Render *diagram* to SVG text without touching the filesystem.

    Parameters
    ----------
    validate
        Run the layout validation rules (overlap, arrow clearance, ...).
        ``False`` skips them: the fast path for programmatic diagrams whose
        layout came from ``auto_layout``. A failed validation only logs, as
        in :meth:`Diagram.render`.
    margin_mm
        Whitespace kept around the drawing's tight bounding box.
    text_as
        ``"path"`` (default) draws every glyph as an outline: identical in
        every viewer, but large and not selectable. ``"text"`` writes SVG
        ``<text>`` elements naming the diagram's font family: a fraction of
        the size, selectable and searchable; a viewer without that font uses
        its fallback, so line widths can differ slightly from the layout.
    """
    if text_as not in _FONTTYPE:
        raise ValueError(f"text_as must be 'path' or 'text', got {text_as!r}")
    import matplotlib
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    # A pyplot-free Agg figure: no GUI backend start-up (seconds under TkAgg
    # with a display), no global figure registry, nothing to close.
    diagram._finalize_canvas_size()
    fig = Figure(figsize=(_span(diagram.xlim), _span(diagram.ylim)))
    FigureCanvasAgg(fig)
    # Axes fill the figure, so one diagram mm is one physical mm and text
    # (sized in pt) keeps its true size against the boxes. add_subplot's
    # default margins shrank the mm grid to ~0.78 of the page: labels sized
    # to fit their boxes overflowed them.
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    diagram.render(ax)
    if validate:
        from ._validate import validate_all

        try:
            validate_all(diagram, fig=fig, ax=ax)
        except ValueError as exc:
            logger.warning(str(exc))
    # Resolves the equal-aspect axes position and the extents of the texts
    # without painting the canvas, which took most of the time.
    fig.draw_without_rendering()
    crop = _drawing_bbox(fig, ax, margin_mm / _MM_PER_INCH)
    boxes = {
        box_id: _box_in_svg_units(fig, ax, diagram._positions[box_id], crop)
        for box_id in diagram._boxes
        if box_id in diagram._positions
    }
    buffer = io.StringIO()
    # A fixed hash salt and no date make the SVG byte-stable for the same
    # diagram, so callers can hash or cache it.
    with matplotlib.rc_context(
        {"svg.hashsalt": "figrecipe-diagram", "svg.fonttype": _FONTTYPE[text_as]}
    ):
        save = getattr(fig, "_figrecipe_original_savefig", fig.savefig)
        save(
            buffer,
            format="svg",
            bbox_inches=crop,
            facecolor="white",
            metadata={"Date": None},
        )
    return DiagramSVG(
        svg=buffer.getvalue(),
        width=crop.width * _PT_PER_INCH,
        height=crop.height * _PT_PER_INCH,
        boxes=boxes,
    )


def _span(limits) -> float:
    """Inches spanned by a pair of mm axis limits."""
    return (limits[1] - limits[0]) / _MM_PER_INCH


def _drawing_bbox(fig, ax, pad_in: float):
    """Bounding box (inches) of what the diagram drew, plus *pad_in*.

    Only the drawn artists count: the hidden axes background patch and the
    spines still span the whole canvas, so ``fig.get_tightbbox`` would keep
    the canvas's empty space.
    """
    from matplotlib.transforms import Bbox

    renderer = fig.canvas.get_renderer()
    drawn = [*ax.patches, *ax.texts, *ax.lines, *ax.collections, *ax.images]
    extents = [a.get_window_extent(renderer) for a in drawn if a.get_visible()]
    if not extents:
        return fig.bbox_inches
    px = Bbox.union(extents)
    return Bbox.from_extents(
        px.x0 / fig.dpi - pad_in,
        px.y0 / fig.dpi - pad_in,
        px.x1 / fig.dpi + pad_in,
        px.y1 / fig.dpi + pad_in,
    )


def _box_in_svg_units(fig, ax, pos, crop) -> Tuple[float, float, float, float]:
    """A box's data-space rectangle as ``(x, y, w, h)`` in cropped SVG units."""
    (x0, y0), (x1, y1) = ax.transData.transform(
        [
            (pos.x_mm - pos.width_mm / 2, pos.y_mm - pos.height_mm / 2),
            (pos.x_mm + pos.width_mm / 2, pos.y_mm + pos.height_mm / 2),
        ]
    )
    scale = _PT_PER_INCH / fig.dpi  # display pixels -> points
    left = x0 * scale - crop.x0 * _PT_PER_INCH
    top = crop.y1 * _PT_PER_INCH - y1 * scale
    return (
        round(left, 3),
        round(top, 3),
        round((x1 - x0) * scale, 3),
        round((y1 - y0) * scale, 3),
    )


# EOF
