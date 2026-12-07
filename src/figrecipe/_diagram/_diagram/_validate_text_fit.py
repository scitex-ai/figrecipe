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

from ._geom import box_rect

if TYPE_CHECKING:
    from ._core import Diagram


def _inner_rect(diagram: "Diagram", bid: str):
    """Box rect shrunk by its horizontal padding (at most a quarter of the width)."""
    left, bottom, right, top = box_rect(diagram._positions[bid])
    pad = min(diagram._boxes[bid].padding_mm, (right - left) / 4.0)
    return left + pad, bottom, right - pad, top


def validate_text_within_own_box(fig, ax, diagram: "Diagram") -> None:
    """Raise ValueError if any box's text extends past its padded inner width.

    Must be called after render. Codeblock internals are skipped (they are
    laid out on a character grid by the codeblock renderer).
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_data = ax.transData.inverted()
    rects = {
        b: box_rect(diagram._positions[b])
        for b in diagram._boxes
        if b in diagram._positions
    }
    problems = []
    for text in ax.texts:
        label = text.get_text().strip()
        if not label or text.get_label() == "__codeblock_internal__":
            continue
        bb = text.get_window_extent(renderer).transformed(to_data)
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


__all__ = ["validate_text_within_own_box"]

# EOF
