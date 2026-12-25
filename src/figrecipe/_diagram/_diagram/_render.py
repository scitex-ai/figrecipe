#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rendering functions for diagram diagrams."""

import math
from typing import TYPE_CHECKING, Dict

from matplotlib.axes import Axes
from matplotlib.patches import (
    FancyArrowPatch,
    FancyBboxPatch,
)

from ..._utils._units import mm_to_pt
from .._shared._styles_native import COLORS as _COLORS
from .._shared._styles_native import (
    get_edge_style,
    get_emphasis_style,
    resolve_font_config,
)

if TYPE_CHECKING:
    from ._core import ArrowSpec, BoxSpec, Diagram
from ._render_shapes import (  # noqa: F401  (re-exported)
    _border_pt,
    _render_codeblock,
    _render_cylinder,
    _render_document,
    _render_file,
)

# Aesthetic pad for FancyBboxPatch rounding (does NOT affect layout) - now 1mm
_AESTHETIC_PAD = 1.0

# matplotlib's own shortening of each end of a FancyArrowPatch (points)
_ARROW_SHRINK_PT = 2.0


def _inset_for_pad(pos, pad: float):
    """(xy, width, height) for a FancyBboxPatch whose padded outline is ``pos``."""
    w = max(pos.width_mm - 2 * pad, 0.0)
    h = max(pos.height_mm - 2 * pad, 0.0)
    return (pos.x_mm - w / 2, pos.y_mm - h / 2), w, h


def _anchor_offset(anchor: str, distance: float):
    """Step of ``distance`` (mm) off a box along ``anchor``'s outward normal.

    Sides step straight out; corners step diagonally (``distance`` per axis).
    ``None`` for an anchor with no outward direction (the centre).
    """
    from ._constants import ANCHOR_POINTS, normalize_anchor

    try:
        rx, ry = ANCHOR_POINTS[normalize_anchor(anchor)]
    except (KeyError, ValueError):
        return None
    nx, ny = 2 * rx - 1, 2 * ry - 1
    if abs(nx) < 1e-9 and abs(ny) < 1e-9:
        return None
    return nx * distance, ny * distance


def _arrow_end_offsets(start, end, src_anc: str, tgt_anc: str, distance: float):
    """Steps (mm) of an arrow's two ends off their boxes, and the share kept.

    Each end steps off its box along the anchor's outward normal, so it stays
    at the anchor whatever the arrow's slope. Where the two anchors face each
    other, a step is at most a quarter of the gap between the two sides: the
    arrow can be long while the gap is small (boxes in neighbouring rows, not
    above each other), and full steps would meet or pass each other there. The
    share is the smallest step over ``distance``; 1.0 where nothing is taken
    back.
    """
    dx, dy = end[0] - start[0], end[1] - start[1]
    dist = math.hypot(dx, dy)
    if dist <= 1e-6 or distance <= 0:
        return (0.0, 0.0), (0.0, 0.0), 1.0

    src_normal = _anchor_offset(src_anc, 1.0)
    tgt_normal = _anchor_offset(tgt_anc, 1.0)
    if src_normal is None or tgt_normal is None:  # a centre: along the line
        src_normal, tgt_normal = (dx / dist, dy / dist), (-dx / dist, -dy / dist)
        steps, facing = [distance, distance], False
    else:
        gaps = [
            delta * n if n * m < 0 else 0.0
            for delta, n, m in zip((dx, dy), src_normal, tgt_normal)
        ]
        steps = [min(distance, gap / 4) if gap > 0 else distance for gap in gaps]
        facing = any(gap > 0 for gap in gaps)
    if not facing and dist <= 2 * distance:
        return (0.0, 0.0), (0.0, 0.0), 1.0
    src_off = tuple(n * step for n, step in zip(src_normal, steps))
    tgt_off = tuple(n * step for n, step in zip(tgt_normal, steps))
    return src_off, tgt_off, min(steps) / distance


def render_container(diagram: "Diagram", ax: Axes, cid: str, container: Dict) -> None:
    """Render a container box."""
    pos = diagram._positions[cid]
    colors = get_emphasis_style(container["emphasis"])
    fill = container.get("fill_color")
    fill = fill if fill is not None else colors["fill"]
    border = container.get("border_color")
    border = border if border is not None else colors["stroke"]

    # The boxstyle pad grows the outline outward; inset by it so the drawn
    # outline is exactly the container's declared geometry.
    box = FancyBboxPatch(
        *_inset_for_pad(pos, 1.0),
        boxstyle="round,pad=1.0,rounding_size=3.0",
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=1,
    )
    ax.add_patch(box)

    if container.get("title"):
        _bg = dict(facecolor="none", edgecolor="none", pad=1.0)
        loc = container.get("title_loc", "upper center")
        _v, _h = (loc.split() + ["center"])[:2]
        hw = pos.width_mm / 2
        hh = pos.height_mm / 2
        ty = pos.y_mm + (hh - 1.5 if _v == "upper" else -hh + 1.5)
        tx = pos.x_mm + (-hw + 3 if _h == "left" else hw - 3 if _h == "right" else 0)
        ha = {"left": "left", "right": "right"}.get(_h, "center")
        va = "top" if _v == "upper" else "bottom"
        ax.text(
            tx,
            ty,
            container["title"],
            ha=ha,
            va=va,
            fontsize=resolve_font_config()["title_size"],
            fontfamily=resolve_font_config()["default_family_chain"],
            fontweight="bold",
            color=colors["text"],
            zorder=7,
            bbox=_bg,
        )

    diagram._render_info[cid] = {"pos": pos}


def render_box(diagram: "Diagram", ax: Axes, bid: str, box: "BoxSpec") -> None:
    """Render a rich text box."""
    pos = diagram._positions[bid]
    colors = get_emphasis_style(box.emphasis)
    fill = box.fill_color or colors["fill"]
    border = box.border_color or colors["stroke"]
    title_color = box.title_color or colors["text"]
    pad = _AESTHETIC_PAD

    # Codeblock with language: take the panel colours from the code theme unless
    # the caller set them explicitly. `resolve_theme_faces` always returns a
    # palette — a discovered Emacs theme if there is one, the inlined Zenburn
    # otherwise — so the panel is dark and the syntax colours are readable on
    # every machine. Previously this only applied when a theme was FOUND, so a
    # machine without Emacs got a light panel painted with dark-theme foreground
    # colours, which is unreadable rather than merely unstyled.
    if box.shape == "codeblock" and box.language and not box.fill_color:
        from ._codeblock import resolve_theme_faces

        faces = resolve_theme_faces()
        fill = faces.get("_bg", fill)
        if not box.border_color:
            border = faces.get("_bg_dark", border)

    if box.shape == "cylinder":
        _render_cylinder(ax, pos, fill, border)
    elif box.shape == "codeblock":
        _render_codeblock(ax, pos, fill, border)
    elif box.shape == "document":
        _render_document(ax, pos, fill, border)
    elif box.shape == "file":
        _render_file(ax, pos, fill, border)
    else:
        shape_styles = {
            "box": f"square,pad={pad}",
            "rounded": f"round,pad={pad},rounding_size=2.0",
            "stadium": f"round,pad={pad},rounding_size=5.0",
        }
        boxstyle = shape_styles.get(box.shape, shape_styles["rounded"])

        patch = FancyBboxPatch(
            *_inset_for_pad(pos, pad),
            boxstyle=boxstyle,
            facecolor=fill,
            edgecolor=border,
            linewidth=_border_pt(),
            zorder=2,
        )
        ax.add_patch(patch)

    # Codeblock with syntax highlighting gets special text rendering
    if box.shape == "codeblock" and box.content and box.language:
        from ._codeblock import render_codeblock_text

        render_codeblock_text(ax, pos, box, fill, title_color, colors)
        diagram._render_info[bid] = {"pos": pos}
        return

    # Title / subtitle / content text layout lives in _render_box_text so this
    # file stays under the 512-line limit (see that module for the per-line
    # vertical stacking rules).
    from ._box_icons import text_area
    from ._render_box_text import render_box_text

    # A box with an icon slot lays its text out beside/below the icon.
    render_box_text(ax, text_area(diagram, bid, pos), box, fill, title_color, colors)

    diagram._render_info[bid] = {"pos": pos}


def render_icon(diagram, ax, iid, icon):
    """Delegate to icons module."""
    from ._icons import render_icon as _ri

    _ri(diagram, ax, iid, icon)


def render_arrow(diagram: "Diagram", ax: Axes, arrow: "ArrowSpec") -> None:
    """Render an arrow."""
    if arrow.source not in diagram._positions or arrow.target not in diagram._positions:
        return

    src_pos = diagram._positions[arrow.source]
    tgt_pos = diagram._positions[arrow.target]

    # Determine anchors
    if arrow.source_anchor == "auto" or arrow.target_anchor == "auto":
        auto_src, auto_tgt = diagram._auto_anchor(src_pos, tgt_pos)
        src_anc = auto_src if arrow.source_anchor == "auto" else arrow.source_anchor
        tgt_anc = auto_tgt if arrow.target_anchor == "auto" else arrow.target_anchor
    else:
        src_anc, tgt_anc = arrow.source_anchor, arrow.target_anchor

    start = diagram._get_anchor(src_pos, src_anc)
    end = diagram._get_anchor(tgt_pos, tgt_anc)

    _DEFAULT_CLEARANCE = 1.0
    clearance = arrow.margin_mm if arrow.margin_mm is not None else _DEFAULT_CLEARANCE
    src_off, tgt_off, share = _arrow_end_offsets(
        start, end, src_anc, tgt_anc, clearance + _AESTHETIC_PAD
    )
    start = (start[0] + src_off[0], start[1] + src_off[1])
    end = (end[0] + tgt_off[0], end[1] + tgt_off[1])
    start = (start[0] + arrow.source_dx, start[1] + arrow.source_dy)
    end = (end[0] + arrow.target_dx, end[1] + arrow.target_dy)
    style = get_edge_style(arrow.style)
    color = _COLORS.get(arrow.color, arrow.color) if arrow.color else style["color"]
    conn = f"arc3,rad={arrow.curve}" if arrow.curve else "arc3,rad=0"
    if arrow.linewidth_mm is not None:
        linewidth_pt = mm_to_pt(arrow.linewidth_mm)
    else:  # the style's ordinary data line width (SCITEX 0.32 mm)
        from .._shared._styles_native import resolve_line_config

        linewidth_pt = mm_to_pt(resolve_line_config()["arrow_mm"])

    patch = FancyArrowPatch(
        posA=start,
        posB=end,
        arrowstyle="-|>",
        color=color,
        linestyle=style["linestyle"],
        linewidth=linewidth_pt,
        connectionstyle=conn,
        mutation_scale=15,
        shrinkA=_ARROW_SHRINK_PT * share,
        shrinkB=_ARROW_SHRINK_PT * share,
        zorder=5,
    )
    ax.add_patch(patch)

    if arrow.label:
        from ._validate import compute_arrow_label_position

        lx, ly = compute_arrow_label_position(
            start, end, arrow.curve, arrow.label_offset_mm
        )
        _label_bg = dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85)
        ax.text(
            lx,
            ly,
            arrow.label,
            ha="center",
            va="center",
            fontsize=resolve_font_config()["edge_label_size"],
            fontfamily=resolve_font_config()["default_family_chain"],
            color=color,
            fontstyle="italic",
            zorder=6,
            bbox=_label_bg,
        )


def draw_all_elements(diagram, ax):
    """Draw all diagram elements onto axes (used by Diagram.render)."""
    ax.clear()
    ax.set_xlim(diagram.xlim)
    ax.set_ylim(diagram.ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    for cid in sorted(
        (c for c in diagram._containers if c in diagram._positions),
        key=lambda c: (
            -(diagram._positions[c].width_mm * diagram._positions[c].height_mm)
        ),
    ):
        render_container(diagram, ax, cid, diagram._containers[cid])
    for bid, box in diagram._boxes.items():
        if bid in diagram._positions:
            render_box(diagram, ax, bid, box)
    for arrow in diagram._arrows:
        render_arrow(diagram, ax, arrow)
    for iid, icon in diagram._icons.items():
        if iid in diagram._positions:
            render_icon(diagram, ax, iid, icon)
    if diagram.title:
        ps = list(diagram._positions.values())
        cx = (
            (
                min(p.x_mm - p.width_mm / 2 for p in ps)
                + max(p.x_mm + p.width_mm / 2 for p in ps)
            )
            / 2
            if ps
            else (diagram.xlim[0] + diagram.xlim[1]) / 2
        )
        ax.text(
            cx,
            diagram.ylim[1] - 5.0,
            diagram.title,
            ha="center",
            va="top",
            fontsize=resolve_font_config()["title_size"],
            fontfamily=resolve_font_config()["default_family_chain"],
            fontweight="bold",
        )
