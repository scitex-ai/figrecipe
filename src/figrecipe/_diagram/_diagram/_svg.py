#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""In-memory SVG export of a Diagram, with box geometry, for web embedding.

``Diagram.save("x.svg")`` crops the SVG by rasterising it and scanning the
pixels, which costs seconds on a few dozen boxes. This path crops from
matplotlib's exact tight bounding box instead (no raster pass) and returns
the SVG text together with every box's rectangle in SVG user units, so a
web page can lay clickable regions over the drawing without parsing it.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, Tuple

if TYPE_CHECKING:
    from ._core import Diagram

__all__ = ["DiagramSVG", "diagram_to_svg"]

#: SVG user units per inch (matplotlib writes SVG in points).
_PT_PER_INCH = 72.0
_MM_PER_INCH = 25.4


@dataclass(frozen=True)
class DiagramSVG:
    """A rendered diagram: SVG text plus box rectangles in the same units.

    ``width`` and ``height`` are the SVG viewport in user units (points).
    ``boxes`` maps each box id to ``(x, y, width, height)`` with the origin
    at the top-left corner, matching SVG coordinates.
    """

    svg: str
    width: float
    height: float
    boxes: Dict[str, Tuple[float, float, float, float]] = field(default_factory=dict)


def diagram_to_svg(
    diagram: "Diagram", *, validate: bool = True, margin_mm: float = 2.0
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
    """
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.transforms import Bbox

    fig, ax = diagram.render(validate=validate)
    try:
        fig.canvas.draw()  # resolves the equal-aspect axes position
        tight = fig.get_tightbbox(fig.canvas.get_renderer())
        pad = margin_mm / _MM_PER_INCH
        crop = Bbox.from_extents(
            tight.x0 - pad, tight.y0 - pad, tight.x1 + pad, tight.y1 + pad
        )
        boxes = {
            box_id: _box_in_svg_units(fig, ax, diagram._positions[box_id], crop)
            for box_id in diagram._boxes
            if box_id in diagram._positions
        }
        buffer = io.StringIO()
        # A fixed hash salt and no date make the SVG byte-stable for the
        # same diagram, so callers can hash or cache it.
        with matplotlib.rc_context({"svg.hashsalt": "figrecipe-diagram"}):
            save = getattr(fig, "_figrecipe_original_savefig", fig.savefig)
            save(
                buffer,
                format="svg",
                bbox_inches=crop,
                facecolor="white",
                metadata={"Date": None},
            )
    finally:
        plt.close(fig)
    return DiagramSVG(
        svg=buffer.getvalue(),
        width=crop.width * _PT_PER_INCH,
        height=crop.height * _PT_PER_INCH,
        boxes=boxes,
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
