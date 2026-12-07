#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shape renderers for diagram boxes (cylinder, codeblock, document, file).

Moved out of ``_render.py`` to keep it under the module line limit.
"""

from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

from ..._utils._units import mm_to_pt


def _border_pt() -> float:
    """Box/container outline width in points: the style's axes thickness."""
    from .._shared._styles_native import resolve_line_config

    return mm_to_pt(resolve_line_config()["border_mm"])


def _render_cylinder(ax, pos, fill, border, zorder=2):
    """Draw a database cylinder shape (rectangle body + top/bottom ellipses)."""

    x = pos.x_mm - pos.width_mm / 2
    y = pos.y_mm - pos.height_mm / 2
    w = pos.width_mm
    h = pos.height_mm
    ry = min(h * 0.18, w * 0.15)  # ellipse half-height

    # Body rectangle (between ellipse centers)
    body = Rectangle(
        (x, y + ry), w, h - 2 * ry, facecolor=fill, edgecolor="none", zorder=zorder
    )
    ax.add_patch(body)

    # Left and right edges of body
    ax.plot(
        [x, x],
        [y + ry, y + h - ry],
        color=border,
        linewidth=_border_pt(),
        zorder=zorder + 0.1,
    )
    ax.plot(
        [x + w, x + w],
        [y + ry, y + h - ry],
        color=border,
        linewidth=_border_pt(),
        zorder=zorder + 0.1,
    )

    # Bottom ellipse (front half only — arc)
    bot = Ellipse(
        (x + w / 2, y + ry),
        w,
        2 * ry,
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder + 0.2,
    )
    ax.add_patch(bot)

    # Top ellipse (full, visible)
    top = Ellipse(
        (x + w / 2, y + h - ry),
        w,
        2 * ry,
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder + 0.3,
    )
    ax.add_patch(top)


def _render_codeblock(ax, pos, fill, border, zorder=2):
    """Draw a code block shape (rounded rectangle with a colored title bar)."""
    x = pos.x_mm - pos.width_mm / 2
    y = pos.y_mm - pos.height_mm / 2
    w = pos.width_mm
    h = pos.height_mm
    bar_h = min(h * 0.18, 4.5)

    # Full rounded box (body + bar as one shape)
    outer = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0,rounding_size=2.0",
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder,
    )
    ax.add_patch(outer)

    # Title bar overlay — plain Rectangle clipped to the outer rounded box
    # so it has rounded top corners but a flat bottom (no seam artifacts)

    bar = Rectangle(
        (x, y + h - bar_h),
        w,
        bar_h + 10,
        facecolor=border,
        edgecolor="none",
        zorder=zorder + 0.05,
    )
    bar.set_clip_path(outer)
    ax.add_patch(bar)

    # Window dots (three small circles in the title bar)
    dot_r = min(bar_h * 0.2, 0.8)
    dot_y = y + h - bar_h / 2
    for i, dot_color in enumerate(["#FF5F56", "#FFBD2E", "#27C93F"]):
        dot_x = x + 2.5 + i * (dot_r * 3)
        ax.plot(
            dot_x,
            dot_y,
            "o",
            color=dot_color,
            markersize=max(dot_r * 1.5, 2),
            zorder=zorder + 0.2,
            markeredgewidth=0,
        )


def _render_document(ax, pos, fill, border, zorder=2):
    """Draw a document/paper shape (rectangle with folded top-right corner)."""

    x = pos.x_mm - pos.width_mm / 2
    y = pos.y_mm - pos.height_mm / 2
    w = pos.width_mm
    h = pos.height_mm
    fold = min(w * 0.15, h * 0.2, 5.0)

    # Main body (pentagon — top-right corner cut)
    body = Polygon(
        [
            (x, y),
            (x + w, y),
            (x + w, y + h - fold),
            (x + w - fold, y + h),
            (x, y + h),
        ],
        closed=True,
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder,
    )
    ax.add_patch(body)

    # Fold triangle (dog-ear)
    fold_tri = Polygon(
        [
            (x + w - fold, y + h),
            (x + w - fold, y + h - fold),
            (x + w, y + h - fold),
        ],
        closed=True,
        facecolor=border,
        edgecolor=border,
        linewidth=_border_pt() * 0.5,
        alpha=0.3,
        zorder=zorder + 0.1,
    )
    ax.add_patch(fold_tri)


def _render_file(ax, pos, fill, border, zorder=2):
    """Draw a file/folder shape (rectangle with tab on top-left)."""

    x = pos.x_mm - pos.width_mm / 2
    y = pos.y_mm - pos.height_mm / 2
    w = pos.width_mm
    h = pos.height_mm
    tab_w = w * 0.35
    tab_h = min(h * 0.15, 3.0)

    # Main body
    body = Rectangle(
        (x, y),
        w,
        h - tab_h,
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder,
    )
    ax.add_patch(body)

    # Tab on top-left
    tab = Polygon(
        [
            (x, y + h - tab_h),
            (x + tab_w, y + h - tab_h),
            (x + tab_w + tab_h, y + h),
            (x, y + h),
        ],
        closed=True,
        facecolor=fill,
        edgecolor=border,
        linewidth=_border_pt(),
        zorder=zorder + 0.1,
    )
    ax.add_patch(tab)


__all__ = [
    "_border_pt",
    "_render_codeblock",
    "_render_cylinder",
    "_render_document",
    "_render_file",
]
