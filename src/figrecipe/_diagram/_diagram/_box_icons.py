#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Icon slots in boxes: ``add_box(..., icon=..., icon_position="left"|"top")``.

The slot is part of the box: auto-sized boxes grow by the icon plus a gap,
the icon is placed from the box geometry after layout, and the box text is
laid out in what remains (so validation measures text against that area).
"""

from typing import TYPE_CHECKING, Optional

from ._specs import PositionSpec

if TYPE_CHECKING:
    from ._core import Diagram
    from ._specs import IconSpec

ICON_GAP_MM = 2.0
SLOTS = ("left", "top")


def box_icon_id(bid: str) -> str:
    return f"{bid}.icon"


def box_icon(diagram: "Diagram", bid: str) -> Optional["IconSpec"]:
    """The IconSpec in box ``bid``'s slot, or None."""
    icon = diagram._icons.get(box_icon_id(bid))
    return icon if icon is not None and icon.box == bid else None


def slot_gap(icon) -> float:
    """Icon-to-text gap of a slot icon (recorded at add_box time from the style)."""
    return icon.gap_mm if icon.gap_mm is not None else ICON_GAP_MM


def slot_growth(slot: str, size_mm: float, gap_mm: float = ICON_GAP_MM):
    """(extra width, extra height) an auto-sized box needs for its slot."""
    step = size_mm + gap_mm
    return (step, 0.0) if slot == "left" else (0.0, step)


def text_area(diagram: "Diagram", bid: str, pos: PositionSpec) -> PositionSpec:
    """The part of box ``bid`` its text may use (the whole box without a slot)."""
    icon = box_icon(diagram, bid)
    if icon is None:
        return pos
    step = icon.size_mm + slot_gap(icon)
    if icon.slot == "left":
        return PositionSpec(
            pos.x_mm + step / 2, pos.y_mm, pos.width_mm - step, pos.height_mm
        )
    return PositionSpec(
        pos.x_mm, pos.y_mm - step / 2, pos.width_mm, pos.height_mm - step
    )


def place_box_icons(diagram: "Diagram") -> None:
    """Put every slot icon at its place inside its (now positioned) box."""
    for iid, icon in diagram._icons.items():
        if icon.box is None or icon.box not in diagram._positions:
            continue
        pos = diagram._positions[icon.box]
        pad = diagram._boxes[icon.box].padding_mm
        s = icon.size_mm
        if icon.slot == "left":
            cx, cy = pos.x_mm - pos.width_mm / 2 + pad + s / 2, pos.y_mm
        else:
            cx, cy = pos.x_mm, pos.y_mm + pos.height_mm / 2 - pad - s / 2
        diagram._positions[iid] = PositionSpec(cx, cy, s, s)


__all__ = [
    "ICON_GAP_MM",
    "SLOTS",
    "box_icon",
    "box_icon_id",
    "place_box_icons",
    "slot_gap",
    "slot_growth",
    "text_area",
]

# EOF
