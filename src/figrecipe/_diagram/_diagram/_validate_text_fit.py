#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R10: rendered text must fit inside its OWN box, sideways included.

R5/R6 check text against other text and against the edges of boxes it does
not belong to, and R3 estimates only the height of a box's text. Neither
caught a label that runs out of the left/right side of its own box. This
rule measures each rendered text and compares it with the inner area of the
box that owns it (box edges minus ``padding_mm``, capped so a small box keeps
at least half its width usable).
"""

from typing import TYPE_CHECKING

from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

from ._geom import box_rect

logger = slogging.getLogger(__name__)

if TYPE_CHECKING:
    from ._core import Diagram


def _inner_rect(diagram: "Diagram", bid: str):
    """Text area of box ``bid`` (minus its icon slot) shrunk by horizontal padding.

    The padding is capped at a quarter of the width per side.
    """
    from ._box_icons import text_area

    area = text_area(diagram, bid, diagram._positions[bid])
    left, bottom, right, top = box_rect(area)
    pad = min(diagram._boxes[bid].padding_mm, (right - left) / 4.0)
    return left + pad, bottom, right - pad, top


def _overlap_mm(a, b) -> float:
    """Smaller side of the intersection of two (x0, y0, x1, y1) rects, 0 if none."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, min(w, h))


def visible_line_extent(raw: str, x0: float, y0: float, x1: float, y1: float,
                        y_up: bool = True) -> tuple:
    """Shrink a multi-line text's extent to its non-blank lines.

    A label may keep a blank leading (or trailing) line on purpose, e.g. to
    leave room above the title for an icon placed with ``add_icon``. The
    rendered extent still spans that blank line, so an icon sitting in it
    looked like an overlap. Lines are assumed to share one height.
    """
    lines = raw.split("\n")
    if len(lines) < 2:
        return x0, y0, x1, y1
    lead = next((i for i, ln in enumerate(lines) if ln.strip()), len(lines))
    trail = next(
        (i for i, ln in enumerate(reversed(lines)) if ln.strip()), len(lines)
    )
    if lead == len(lines) or (lead == 0 and trail == 0):
        return x0, y0, x1, y1
    ylo, yhi = min(y0, y1), max(y0, y1)
    line_h = (yhi - ylo) / len(lines)
    top_cut, bottom_cut = lead * line_h, trail * line_h
    if y_up:  # the first line is at the high end of the axis
        return x0, ylo + bottom_cut, x1, yhi - top_cut
    return x0, ylo + top_cut, x1, yhi - bottom_cut


def validate_text_within_own_box(fig, ax, diagram: "Diagram") -> None:
    """Raise ValueError if any box's text extends past its padded inner width.

    Must be called after render. Codeblock internals are skipped (they are
    laid out on a character grid by the codeblock renderer).
    """
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    to_data = ax.transData.inverted()
    rects = {
        b: box_rect(diagram._positions[b])
        for b in diagram._boxes
        if b in diagram._positions
    }
    icon_rects = {
        iid: box_rect(diagram._positions[iid])
        for iid in diagram._icons
        if iid in diagram._positions
    }
    problems = []
    for text in ax.texts:
        label = text.get_text().strip()
        if not label or text.get_label() in (
            "__codeblock_internal__",
            "__icon_glyph__",
        ):
            continue
        bb = text.get_window_extent(renderer).transformed(to_data)
        visible = visible_line_extent(
            text.get_text(), bb.x0, bb.y0, bb.x1, bb.y1, not ax.yaxis_inverted()
        )
        for iid, irect in icon_rects.items():
            if _overlap_mm(visible, irect) > 0.05:
                problems.append(f"text '{label[:40]}' overlaps icon '{iid}'")
        cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2
        owner = next(
            (
                b
                for b, (x0, y0, x1, y1) in rects.items()
                if x0 <= cx <= x1 and y0 <= cy <= y1
            ),
            None,
        )
        if owner is None:
            continue
        left, _bottom, right, _top = _inner_rect(diagram, owner)
        over = max(left - bb.x0, bb.x1 - right, 0.0)
        if over > 0.05:  # sub-0.05 mm differences are rasterisation noise
            problems.append(
                f"text '{label[:40]}' overflows the padded width of box "
                f"'{owner}' by {over:.1f}mm (text {bb.width:.1f}mm, inner "
                f"{right - left:.1f}mm)"
            )
    if problems:
        raise ValueError("; ".join(problems))


def validate_text_fits_boxes(diagram: "Diagram") -> None:
    """Warn if a box has more text lines than fit within its padded area.

    Estimates text height from font sizes (1pt ≈ 0.35mm) and checks
    against the box inner height (height - 2*padding).
    """
    _PT_TO_MM = 0.35  # approximate pt → mm conversion

    for bid, box in diagram._boxes.items():
        if bid not in diagram._positions:
            continue
        pos = diagram._positions[bid]
        inner_h = pos.height_mm - 2 * box.padding_mm

        # Estimate total text height
        text_h = 11 * _PT_TO_MM  # title always present
        if box.subtitle:
            text_h += 9 * _PT_TO_MM
        text_h += len(box.content) * 8 * _PT_TO_MM

        if text_h > inner_h:
            logger.warning(
                f"Box '{bid}' text (~{text_h:.1f}mm) exceeds "
                f"inner height ({inner_h:.1f}mm). "
                f"Increase box height or reduce content."
            )


__all__ = ["validate_text_fits_boxes", "validate_text_within_own_box"]

# EOF
