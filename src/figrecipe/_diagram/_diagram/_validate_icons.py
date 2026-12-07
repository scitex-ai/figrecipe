#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R11: icons fit where they are placed.

- A box's icon slot must fit inside the box (icon plus 2 mm, or the padding
  if smaller, on both sides across the slot; room left for text along it).
- A free-standing icon must lie fully inside or fully outside every box and
  container: one that straddles an outline reads as a drawing error.
- Every icon must lie inside the canvas.

Text overlapping an icon is checked after rendering by R10.
"""

from typing import TYPE_CHECKING

from ._box_icons import slot_gap
from ._geom import box_rect

if TYPE_CHECKING:
    from ._core import Diagram

_EPS = 0.05  # mm
# Across the slot an icon needs this much room to the outline (or the box
# padding, if smaller); along it, the full padding plus the text gap.
_SLOT_CLEARANCE_MM = 2.0


def _inside(inner, outer) -> bool:
    return (
        inner[0] >= outer[0] - _EPS
        and inner[1] >= outer[1] - _EPS
        and inner[2] <= outer[2] + _EPS
        and inner[3] <= outer[3] + _EPS
    )


def _disjoint(a, b) -> bool:
    return (
        a[2] <= b[0] + _EPS
        or b[2] <= a[0] + _EPS
        or a[3] <= b[1] + _EPS
        or b[3] <= a[1] + _EPS
    )


def validate_icons(diagram: "Diagram") -> None:
    """Raise ValueError listing every icon placement problem."""
    problems = []
    for bid, box in diagram._boxes.items():
        icon = diagram._icons.get(f"{bid}.icon")
        if icon is None or icon.box != bid or bid not in diagram._positions:
            continue
        pos = diagram._positions[bid]
        across = pos.height_mm if icon.slot == "left" else pos.width_mm
        along = pos.width_mm if icon.slot == "left" else pos.height_mm
        clearance = min(box.padding_mm, _SLOT_CLEARANCE_MM)
        if icon.size_mm + 2 * clearance > across + _EPS:
            problems.append(
                f"icon slot of '{bid}' ({icon.size_mm:.1f}mm) does not fit the "
                f"box {'height' if icon.slot == 'left' else 'width'} "
                f"({across:.1f}mm, {clearance:.1f}mm clearance each side)"
            )
        if icon.size_mm + slot_gap(icon) + 2 * box.padding_mm >= along:
            problems.append(f"icon slot of '{bid}' leaves no room for its text")

    outlines = {
        eid: box_rect(diagram._positions[eid])
        for eid in list(diagram._boxes) + list(diagram._containers)
        if eid in diagram._positions
    }
    canvas = (diagram.xlim[0], diagram.ylim[0], diagram.xlim[1], diagram.ylim[1])
    for iid, icon in diagram._icons.items():
        if iid not in diagram._positions:
            continue
        rect = box_rect(diagram._positions[iid])
        if not _inside(rect, canvas):
            problems.append(f"icon '{iid}' extends outside the canvas")
        if icon.box is not None:
            continue
        for eid, outline in outlines.items():
            if not (_inside(rect, outline) or _disjoint(rect, outline)):
                problems.append(f"icon '{iid}' straddles the outline of '{eid}'")
    if problems:
        raise ValueError("; ".join(problems))


__all__ = ["validate_icons"]

# EOF
