#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Icon rendering for diagram diagrams.

Supports built-in icons (warning, check, cross, info, lock), registered
icon packs (``pack@version:name``) and file-based icons (PNG, JPG, SVG).
"""

from typing import TYPE_CHECKING

from matplotlib.axes import Axes

# Label of glyph texts drawn as part of an icon (validation skips them).
ICON_GLYPH_LABEL = "__icon_glyph__"

if TYPE_CHECKING:
    from ._core import Diagram, IconSpec


# ── Built-in icon renderers ──────────────────────────────────────────


def _style_icon_color() -> str:
    """Default colour of pack icons: the style's ``diagram.icon_color``."""
    from .._shared._styles_native import resolve_icon_config

    return str(resolve_icon_config()["icon_color"])


def _glyph_pt(h_mm: float, frac: float) -> float:
    """Point size for a glyph ``frac`` of an icon's height, never below 6 pt."""
    from .._shared._styles_native import MIN_TEXT_PT

    return max(MIN_TEXT_PT, h_mm * frac * 72.0 / 25.4)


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
        fontsize=_glyph_pt(h, 0.45),
        fontweight="bold",
        color=color,
        zorder=7,
        label=ICON_GLYPH_LABEL,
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
        fontsize=_glyph_pt(h, 0.45),
        fontweight="bold",
        fontstyle="italic",
        color=color,
        zorder=7,
        label=ICON_GLYPH_LABEL,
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

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}


def render_icon(
    diagram: "Diagram",
    ax: Axes,
    iid: str,
    icon: "IconSpec",
) -> None:
    """Render an icon: built-in, registered pack@version:name, or local file.

    SVG artwork is drawn as Matplotlib vector paths. An SVG that uses features
    the vector path cannot reproduce is rasterised instead, with a warning.
    """
    import warnings
    from hashlib import sha256

    from ..._host._hosting import HostRefusal, is_hosted

    pos = diagram._positions[iid]
    alpha = icon.opacity
    cx, cy = pos.x_mm, pos.y_mm
    w, h = pos.width_mm, pos.height_mm
    diagram._render_info[iid] = {"pos": pos}

    if icon.source in _BUILTINS:
        _BUILTINS[icon.source](ax, cx, cy, w, h, icon.color or "#333333", alpha)
        return

    copy = getattr(diagram, "_icon_local_copies", {}).get(iid)
    if copy is not None and copy[:2] != (icon.source, icon.sha256):
        copy = None
    if copy is not None:
        _, _, suffix, asset_bytes = copy
        fpath = None
        is_pack = True
    else:
        fpath, suffix, asset_bytes, is_pack = _read_icon_asset(diagram, iid, icon)
    if asset_bytes is None or suffix not in _IMAGE_SUFFIXES | {".svg"}:
        warnings.warn(
            f"Icon {icon.id!r}: {icon.source!r} is not a built-in icon or a "
            "readable PNG/JPEG/SVG file; nothing drawn",
            UserWarning,
            stacklevel=2,
        )
        return

    if is_pack:
        digest = sha256(asset_bytes).hexdigest()
        if icon.sha256 is not None and icon.sha256 != digest:
            raise ValueError(f"Icon {icon.source!r} does not match its recipe SHA-256")
        icon.sha256 = digest

    if suffix in _IMAGE_SUFFIXES:
        _render_image_icon(ax, asset_bytes, suffix[1:], cx, cy, w, alpha)
        return

    from ._svg_vector import UnsupportedSVGError, draw_svg_vector

    # Pack icons follow the diagram palette; plain SVGs keep SVG's black default.
    current = icon.color or (_style_icon_color() if is_pack else "black")
    try:
        draw_svg_vector(ax, asset_bytes, cx, cy, w, h, current, alpha)
    except UnsupportedSVGError as exc:
        if is_hosted():
            # The rasteriser follows references out of the SVG file.
            raise HostRefusal(
                f"The icon {icon.source!r} uses SVG features that cannot be drawn "
                f"here ({exc}). Save it as PNG and use that file."
            ) from exc
        warnings.warn(
            f"Icon {icon.id!r} ({icon.source}) cannot be drawn as vectors "
            f"({exc}); rasterising it at 300 dpi instead",
            UserWarning,
            stacklevel=2,
        )
        _render_svg_icon(
            ax,
            fpath,
            cx,
            cy,
            w,
            alpha,
            strict=is_pack,
            content=asset_bytes if copy is not None else None,
        )


def _read_icon_asset(diagram, iid, icon):
    from ..._host._project_files import locate, open_named
    from ..._serializer._clew import record_input
    from ._icon_local import local_icon_path
    from ._icon_packs import resolve_named_icon

    local_asset = local_icon_path(diagram, iid)
    named_asset = local_asset or resolve_named_icon(str(icon.source))
    fpath = named_asset if named_asset is not None else locate(icon.source)
    suffix = fpath.suffix.lower()
    is_pack = named_asset is not None
    if not fpath.is_file() or suffix not in _IMAGE_SUFFIXES | {".svg"}:
        return fpath, suffix, None, is_pack
    if is_pack and local_asset is None:
        asset_bytes = fpath.read_bytes()
    else:
        with open_named(local_asset or icon.source) as stream:
            asset_bytes = stream.read()
    record_input(fpath)
    return fpath, suffix, asset_bytes, is_pack


def _render_image_icon(ax, content, kind, cx, cy, w, alpha):
    """Render a raster image icon (PNG/JPG) from its bytes."""
    from io import BytesIO

    import matplotlib.image as mpimg

    image = mpimg.imread(BytesIO(content), format=kind)
    _place_raster(ax, image, cx, cy, w, alpha)


def _place_raster(ax, img, cx, cy, w, alpha):
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage

    dpi = ax.figure.dpi
    fig_w_inch = ax.figure.get_figwidth()
    data_w = ax.get_xlim()[1] - ax.get_xlim()[0]
    px_per_mm = (fig_w_inch * dpi) / data_w
    target_px = w * px_per_mm
    img_px = img.shape[1]
    zoom = target_px / img_px if img_px > 0 else 1.0
    ax.add_artist(
        AnnotationBbox(
            OffsetImage(img, zoom=zoom, alpha=alpha), (cx, cy), frameon=False, zorder=6
        )
    )


def _render_svg_icon(ax, fpath, cx, cy, w, alpha, *, strict=False, content=None):
    """Rasterise an SVG icon (fallback; requires svglib + reportlab)."""
    try:
        from io import BytesIO

        import matplotlib.image as mpimg
        from reportlab.graphics import renderPM
        from svglib.svglib import svg2rlg
    except ImportError as exc:
        if strict:
            raise ImportError(
                "Rasterising this SVG icon requires svglib and ReportLab"
            ) from exc
        import warnings

        warnings.warn(
            f"SVG icon {fpath} needs svglib and ReportLab to rasterise; "
            "drawing an [SVG] placeholder",
            UserWarning,
            stacklevel=3,
        )
        ax.text(
            cx,
            cy,
            "[SVG]",
            ha="center",
            va="center",
            fontsize=6,
            color="#999999",
            zorder=7,
            label=ICON_GLYPH_LABEL,
        )
        return
    bio = BytesIO()
    source = BytesIO(content) if content is not None else str(fpath)
    renderPM.drawToFile(svg2rlg(source), bio, fmt="PNG", dpi=300)
    bio.seek(0)
    _place_raster(ax, mpimg.imread(bio, format="png"), cx, cy, w, alpha)


# EOF
