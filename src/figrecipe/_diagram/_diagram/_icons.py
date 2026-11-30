#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Icon rendering for diagram diagrams.

Supports built-in icons (warning, check, cross, info, lock)
and file-based icons (PNG, JPG, SVG).
"""

from typing import TYPE_CHECKING

from matplotlib.axes import Axes

if TYPE_CHECKING:
    from ._core import Diagram, IconSpec


# ── Built-in icon renderers ──────────────────────────────────────────


def _icon_warning(ax, cx, cy, w, h, color, alpha):
    """Warning triangle with exclamation mark."""
    from matplotlib.patches import Polygon

    hw, hh = w / 2, h / 2
    tri = Polygon(
        [(cx, cy + hh), (cx - hw, cy - hh), (cx + hw, cy - hh)],
        closed=True,
        facecolor="#FFCC00",
        edgecolor=color,
        linewidth=1.5,
        alpha=alpha,
        zorder=6,
    )
    ax.add_patch(tri)
    ax.text(
        cx,
        cy - hh * 0.15,
        "!",
        ha="center",
        va="center",
        fontsize=h * 0.6,
        fontweight="bold",
        color=color,
        zorder=7,
    )


def _icon_check(ax, cx, cy, w, h, color, alpha):
    """Green checkmark circle."""
    from matplotlib.patches import Circle

    r = min(w, h) / 2
    circ = Circle(
        (cx, cy),
        r,
        facecolor="#90EE90",
        edgecolor=color,
        linewidth=1.5,
        alpha=alpha,
        zorder=6,
    )
    ax.add_patch(circ)
    ax.plot(
        [cx - r * 0.4, cx - r * 0.05, cx + r * 0.45],
        [cy, cy - r * 0.35, cy + r * 0.35],
        color=color,
        linewidth=2,
        solid_capstyle="round",
        zorder=7,
    )


def _icon_cross(ax, cx, cy, w, h, color, alpha):
    """Red X-mark circle."""
    from matplotlib.patches import Circle

    r = min(w, h) / 2
    circ = Circle(
        (cx, cy),
        r,
        facecolor="#FFB6C1",
        edgecolor=color,
        linewidth=1.5,
        alpha=alpha,
        zorder=6,
    )
    ax.add_patch(circ)
    d = r * 0.35
    ax.plot(
        [cx - d, cx + d],
        [cy - d, cy + d],
        color=color,
        linewidth=2,
        solid_capstyle="round",
        zorder=7,
    )
    ax.plot(
        [cx - d, cx + d],
        [cy + d, cy - d],
        color=color,
        linewidth=2,
        solid_capstyle="round",
        zorder=7,
    )


def _icon_info(ax, cx, cy, w, h, color, alpha):
    """Info circle with 'i'."""
    from matplotlib.patches import Circle

    r = min(w, h) / 2
    circ = Circle(
        (cx, cy),
        r,
        facecolor="#B0C4DE",
        edgecolor=color,
        linewidth=1.5,
        alpha=alpha,
        zorder=6,
    )
    ax.add_patch(circ)
    ax.text(
        cx,
        cy,
        "i",
        ha="center",
        va="center",
        fontsize=h * 0.55,
        fontweight="bold",
        fontstyle="italic",
        color=color,
        zorder=7,
    )


def _icon_lock(ax, cx, cy, w, h, color, alpha):
    """Padlock icon."""
    from matplotlib.patches import Arc, FancyBboxPatch

    bw, bh = w * 0.6, h * 0.45
    body = FancyBboxPatch(
        (cx - bw / 2, cy - h * 0.35),
        bw,
        bh,
        boxstyle="round,pad=0.3",
        facecolor="#FFD700",
        edgecolor=color,
        linewidth=1.5,
        alpha=alpha,
        zorder=6,
    )
    ax.add_patch(body)
    arc = Arc(
        (cx, cy + h * 0.05),
        bw * 0.6,
        h * 0.5,
        angle=0,
        theta1=0,
        theta2=180,
        color=color,
        linewidth=2,
        zorder=7,
    )
    ax.add_patch(arc)


_BUILTINS = {
    "warning": _icon_warning,
    "check": _icon_check,
    "cross": _icon_cross,
    "info": _icon_info,
    "lock": _icon_lock,
}


# ── Main render function ─────────────────────────────────────────────


def render_icon(
    diagram: "Diagram",
    ax: Axes,
    iid: str,
    icon: "IconSpec",
) -> None:
    """Render an icon (built-in path or image file)."""
    from hashlib import sha256
    from pathlib import Path

    from ..._serializer._clew import record_input
    from ._icon_packs import resolve_named_icon

    pos = diagram._positions[iid]
    color = icon.color or "#333333"
    alpha = icon.opacity
    cx, cy = pos.x_mm, pos.y_mm
    w, h = pos.width_mm, pos.height_mm

    if icon.source in _BUILTINS:
        _BUILTINS[icon.source](ax, cx, cy, w, h, color, alpha)
    else:
        named_asset = resolve_named_icon(str(icon.source))
        fpath = named_asset if named_asset is not None else Path(icon.source)
        if named_asset is not None:
            asset_bytes = fpath.read_bytes()
            digest = sha256(asset_bytes).hexdigest()
            if icon.sha256 is not None and icon.sha256 != digest:
                raise ValueError(f"Icon {icon.source!r} does not match its recipe SHA-256")
            icon.sha256 = digest
        if fpath.is_file() and fpath.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}:
            record_input(fpath)
        if fpath.exists() and fpath.suffix.lower() in (".png", ".jpg", ".jpeg"):
            _render_image_icon(ax, fpath, cx, cy, w, alpha)
        elif fpath.exists() and fpath.suffix.lower() == ".svg":
            if named_asset is None or not _render_vector_icon(
                ax, asset_bytes, cx, cy, w, h, color, alpha
            ):
                _render_svg_icon(ax, fpath, cx, cy, w, alpha, strict=named_asset is not None)

    diagram._render_info[iid] = {"pos": pos}


def _render_image_icon(ax, fpath, cx, cy, w, alpha):
    """Render a raster image icon (PNG/JPG)."""
    import matplotlib.image as mpimg
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage

    img = mpimg.imread(str(fpath))
    dpi = ax.figure.dpi
    fig_w_inch = ax.figure.get_figwidth()
    data_w = ax.get_xlim()[1] - ax.get_xlim()[0]
    px_per_mm = (fig_w_inch * dpi) / data_w
    target_px = w * px_per_mm
    img_px = img.shape[1]
    zoom = target_px / img_px if img_px > 0 else 1.0
    im = OffsetImage(img, zoom=zoom, alpha=alpha)
    ab = AnnotationBbox(im, (cx, cy), frameon=False, zorder=6)
    ax.add_artist(ab)


def _render_svg_icon(ax, fpath, cx, cy, w, alpha, *, strict=False):
    """Render an SVG icon (requires svglib + reportlab)."""
    try:
        from io import BytesIO

        import matplotlib.image as mpimg
        from matplotlib.offsetbox import AnnotationBbox, OffsetImage
        from reportlab.graphics import renderPM
        from svglib.svglib import svg2rlg

        drawing = svg2rlg(str(fpath))
        bio = BytesIO()
        renderPM.drawToFile(drawing, bio, fmt="PNG", dpi=300)
        bio.seek(0)
        img = mpimg.imread(bio, format="png")
        dpi = ax.figure.dpi
        fig_w_inch = ax.figure.get_figwidth()
        data_w = ax.get_xlim()[1] - ax.get_xlim()[0]
        px_per_mm = (fig_w_inch * dpi) / data_w
        target_px = w * px_per_mm
        img_px = img.shape[1]
        zoom = target_px / img_px if img_px > 0 else 1.0
        im = OffsetImage(img, zoom=zoom, alpha=alpha)
        ab = AnnotationBbox(im, (cx, cy), frameon=False, zorder=6)
        ax.add_artist(ab)
    except ImportError as exc:
        if strict:
            raise ImportError("Rendering this SVG icon requires svglib and ReportLab") from exc
        ax.text(
            cx,
            cy,
            "[SVG]",
            ha="center",
            va="center",
            fontsize=6,
            color="#999999",
            zorder=7,
        )


def _render_vector_icon(ax, svg, cx, cy, width, height, color, alpha):
    """Draw a viewBox with plain SVG paths using Matplotlib vector artists."""
    from xml.etree import ElementTree

    from fontTools.pens.basePen import BasePen
    from fontTools.svgLib.path import parse_path
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    from matplotlib.transforms import Affine2D

    root = ElementTree.fromstring(svg)
    paths = list(root)
    if (
        "viewBox" not in root.attrib
        or not paths
        or any(
            node.tag.rsplit("}", 1)[-1] != "path"
            or not node.attrib.keys() <= {"d", "id"}
            for node in paths
        )
        or not root.attrib.keys() <= {"viewBox", "width", "height", "id", "version"}
    ):
        return False

    left, top, source_width, source_height = map(float, root.attrib["viewBox"].replace(",", " ").split())
    scale = min(width / source_width, height / source_height)
    transform = (
        Affine2D()
        .translate(-left - source_width / 2, -top - source_height / 2)
        .scale(scale, -scale)
        .translate(cx, cy)
    )

    class IconPen(BasePen):
        def __init__(self):
            super().__init__(None)
            self.vertices = []
            self.codes = []

        def _moveTo(self, point):
            self.vertices.append(point)
            self.codes.append(Path.MOVETO)

        def _lineTo(self, point):
            self.vertices.append(point)
            self.codes.append(Path.LINETO)

        def _curveToOne(self, *points):
            self.vertices.extend(points)
            self.codes.extend([Path.CURVE4] * 3)

        def _qCurveToOne(self, *points):
            self.vertices.extend(points)
            self.codes.extend([Path.CURVE3] * 2)

        def _closePath(self):
            self.vertices.append((0, 0))
            self.codes.append(Path.CLOSEPOLY)

    for node in paths:
        pen = IconPen()
        parse_path(node.attrib["d"], pen)
        patch = PathPatch(
            Path(pen.vertices, pen.codes),
            transform=transform + ax.transData,
            facecolor=color,
            edgecolor="none",
            alpha=alpha,
            zorder=6,
        )
        ax.add_patch(patch)
    return True


# EOF
