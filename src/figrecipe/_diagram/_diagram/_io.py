#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serialization and deserialization for Diagram diagrams."""

from typing import TYPE_CHECKING, Any, Dict

from ..._utils._optional import missing_extra
from ..._utils._reproducible import now_isoformat

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc


try:
    from scitex_logging import getLogger

    logger = getLogger(__name__)
except ImportError:
    logger = slogging.getLogger(__name__)

if TYPE_CHECKING:
    from ._core import Diagram


def _plain(obj):
    """Recursively convert recipe values to types accepted by the safe YAML dumper."""
    from pathlib import PurePath

    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, str):
        return str(obj)
    if isinstance(obj, PurePath):
        return str(obj)
    if hasattr(obj, "tolist") and not isinstance(obj, (str, bytes)):
        return _plain(obj.tolist())  # numpy scalar (-> Python) or array
    return obj


def diagram_to_dict(info: "Diagram") -> Dict[str, Any]:
    """Convert diagram specification to dictionary for serialization.

    Parameters
    ----------
    info : Diagram
        The diagram to serialize.

    Returns
    -------
    dict
        Dictionary representation suitable for YAML recipe.
    """
    from dataclasses import asdict

    from ._icon_packs import icon_assets

    icons = [asdict(icon) for icon in info._icons.values()]
    assets = icon_assets(icons)
    return _plain(
        {
            "title": info.title,
            **({"icons": icons} if icons else {}),
            **({"icon_assets": assets} if assets else {}),
            "width_mm": info.width_mm,
            "height_mm": info.height_mm,
            "xlim": list(info.xlim),
            "ylim": list(info.ylim),
            "boxes": [
                {
                    "id": box.id,
                    "title": box.title,
                    "subtitle": box.subtitle,
                    "content": box.content,
                    "emphasis": box.emphasis,
                    "shape": box.shape,
                    "fill_color": box.fill_color,
                    "border_color": box.border_color,
                    "title_color": box.title_color,
                    "padding_mm": box.padding_mm,
                    "margin_mm": box.margin_mm,
                }
                for box in info._boxes.values()
            ],
            "containers": [
                {
                    "id": cid,
                    "title": cont.get("title"),
                    "children": cont.get("children", []),
                    "emphasis": cont.get("emphasis", "muted"),
                    "fill_color": cont.get("fill_color"),
                    "border_color": cont.get("border_color"),
                    "direction": cont.get("direction", "row"),
                    "gap_mm": cont.get("gap_mm", 8.0),
                    "padding_mm": cont.get("padding_mm", 8.0),
                }
                for cid, cont in info._containers.items()
            ],
            "arrows": [
                {
                    "id": arrow.id,
                    "source": arrow.source,
                    "target": arrow.target,
                    "source_dx": arrow.source_dx,
                    "source_dy": arrow.source_dy,
                    "target_dx": arrow.target_dx,
                    "target_dy": arrow.target_dy,
                    "label_offset_mm": (
                        list(arrow.label_offset_mm)
                        if arrow.label_offset_mm is not None
                        else None
                    ),
                    "margin_mm": arrow.margin_mm,
                    "source_anchor": arrow.source_anchor,
                    "target_anchor": arrow.target_anchor,
                    "label": arrow.label,
                    "style": arrow.style,
                    "color": arrow.color,
                    "curve": arrow.curve,
                    "linewidth_mm": arrow.linewidth_mm,
                }
                for arrow in info._arrows
            ],
            "positions": {
                pid: {
                    "x_mm": pos.x_mm,
                    "y_mm": pos.y_mm,
                    "width_mm": pos.width_mm,
                    "height_mm": pos.height_mm,
                }
                for pid, pos in info._positions.items()
            },
        }
    )


def diagram_from_dict(data: Dict[str, Any]) -> "Diagram":
    """Create Diagram from dictionary (recipe reproduction).

    Parameters
    ----------
    data : dict
        Dictionary from to_dict() or YAML recipe.

    Returns
    -------
    Diagram
        Reconstructed diagram.
    """
    from ._core import ArrowSpec, BoxSpec, Diagram, IconSpec, PositionSpec

    width_mm = data.get("width_mm", 200.0)
    height_mm = data.get("height_mm", 120.0)

    diagram = Diagram(
        title=data.get("title"),
        width_mm=width_mm,
        height_mm=height_mm,
    )

    # Restore expanded limits if available (auto_layout may have expanded them)
    if "xlim" in data:
        diagram.xlim = tuple(data["xlim"])
    if "ylim" in data:
        diagram.ylim = tuple(data["ylim"])

    # Restore positions first
    for pid, pos in data.get("positions", {}).items():
        diagram._positions[pid] = PositionSpec(
            x_mm=pos.get("x_mm", 0.0),
            y_mm=pos.get("y_mm", 0.0),
            width_mm=pos.get("width_mm", 0.0),
            height_mm=pos.get("height_mm", 0.0),
        )

    for icon_data in data.get("icons", []):
        icon = IconSpec(**icon_data)
        diagram._icons[icon.id] = icon

    # Restore boxes
    for box_data in data.get("boxes", []):
        diagram._boxes[box_data["id"]] = BoxSpec(
            id=box_data["id"],
            title=box_data["title"],
            subtitle=box_data.get("subtitle"),
            content=box_data.get("content", []),
            emphasis=box_data.get("emphasis", "normal"),
            shape=box_data.get("shape", "rounded"),
            fill_color=box_data.get("fill_color"),
            border_color=box_data.get("border_color"),
            title_color=box_data.get("title_color"),
            padding_mm=box_data.get("padding_mm", 5.0),
            margin_mm=box_data.get("margin_mm", 0.0),
        )

    # Restore containers
    for cont_data in data.get("containers", []):
        diagram._containers[cont_data["id"]] = {
            "title": cont_data.get("title"),
            "children": cont_data.get("children", []),
            "emphasis": cont_data.get("emphasis", "muted"),
            "fill_color": cont_data.get("fill_color"),
            "border_color": cont_data.get("border_color"),
            "direction": cont_data.get("direction", "row"),
            "gap_mm": cont_data.get("gap_mm", 8.0),
            "padding_mm": cont_data.get("padding_mm", 8.0),
        }

    # Restore arrows
    for arrow_data in data.get("arrows", []):
        diagram._arrows.append(
            ArrowSpec(
                id=arrow_data.get("id"),
                source_dx=arrow_data.get("source_dx", 0.0),
                source_dy=arrow_data.get("source_dy", 0.0),
                target_dx=arrow_data.get("target_dx", 0.0),
                target_dy=arrow_data.get("target_dy", 0.0),
                label_offset_mm=(
                    tuple(arrow_data["label_offset_mm"])
                    if arrow_data.get("label_offset_mm") is not None
                    else None
                ),
                margin_mm=arrow_data.get("margin_mm"),
                source=arrow_data["source"],
                target=arrow_data["target"],
                source_anchor=arrow_data.get("source_anchor", "auto"),
                target_anchor=arrow_data.get("target_anchor", "auto"),
                label=arrow_data.get("label"),
                style=arrow_data.get("style", "solid"),
                color=arrow_data.get("color"),
                curve=arrow_data.get("curve", 0.0),
                linewidth_mm=arrow_data.get("linewidth_mm"),
            )
        )

    return diagram


def save_diagram_recipe(
    diagram: "Diagram",
    path,
    dpi: int = 200,
):
    """Save a standalone YAML recipe for a Diagram.

    Parameters
    ----------
    diagram : Diagram
        The diagram to save.
    path : str or Path
        Output YAML path.
    dpi : int
        DPI used for rendering.

    Returns
    -------
    Path
        Path to saved YAML file.
    """
    from pathlib import Path

    import yaml

    from ...styles._rcparams import capture_rcparams_delta
    from .._shared._styles_native import resolve_font_config

    path = Path(path)
    data = diagram_to_dict(diagram)

    recipe = {
        "figrecipe": "1.0",
        "type": "diagram",
        "created": now_isoformat(),
        "dpi": dpi,
        "font_config": resolve_font_config(warn_if_fallback=False),
        "rcparams": capture_rcparams_delta(),
        "diagram": data,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        # safe_dump: plain YAML only, so yaml.safe_load (icon_credits, other
        # tools) can read every recipe; a non-plain value fails here, loudly.
        yaml.safe_dump(_plain(recipe), f, default_flow_style=False, sort_keys=False)

    return path


_RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}


def _save_raster_cropped(fig, path, dpi, watermark=False):
    """Render, crop and (optionally) watermark in memory; write ``path`` once.

    The output file is never read back. Inside a Clew session, reading the
    file just written would be captured as an input of the run, hashed
    before the new bytes landed, so a changed diagram looked stale and the
    run was linked to whichever earlier run produced that file.
    Returns the written image size in pixels.
    """
    from io import BytesIO

    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    from figrecipe._utils._crop import crop

    buf = BytesIO()
    ext = path.suffix.lower().lstrip(".")
    fmt = {"jpg": "jpeg", "tif": "tiff"}.get(ext, ext)
    fig.savefig(buf, format=fmt, dpi=dpi, facecolor="white")
    buf.seek(0)
    with Image.open(buf) as img:
        img.load()
        cropped = crop(img, margin_mm=1.0, return_image=True)
    if watermark:
        cropped = _watermark_image(cropped, dpi)
    # crop() with an explicit full-image box only writes (keeps its DPI and
    # PNG-text handling); nothing is read from ``path``.
    crop(
        cropped,
        output_path=path,
        crop_box=(0, 0, cropped.width, cropped.height),
        margin_px=0,
    )
    return cropped.size


def _add_watermark(path, dpi=200):
    """Stamp 'Plotted by {BRAND_NAME}' on bottom-right of a saved image."""
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    from ..._utils._write_image import write_image

    write_image(_watermark_image(Image.open(path), dpi), path)


def _watermark_image(img, dpi=200):
    """Return ``img`` with 'Plotted by {BRAND_NAME}' stamped bottom-right."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    from figrecipe._branding import BRAND_NAME

    dpi_info = img.info.get("dpi")
    img = img.convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(8, int(7 * dpi / 72))  # 7pt → pixels
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", font_size)
    except (OSError, IOError):
        font = ImageFont.load_default()
    from figrecipe import __version__ as _version

    display = "FigRecipe" if BRAND_NAME == "figrecipe" else BRAND_NAME
    text = f"Plotted by {display} v{_version}"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = img.width - tw - 8, img.height - th - 6
    draw.text((x, y), text, font=font, fill=(170, 170, 170, 217))  # alpha~0.85
    img = Image.alpha_composite(img, overlay).convert("RGB")
    if dpi_info is not None:
        img.info["dpi"] = dpi_info
    logger.info("watermark added: '%s' (%dpx font at %d DPI)", text, font_size, dpi)
    return img


def _render_to_file(
    diagram: "Diagram",
    path,
    dpi: int = 200,
    save_recipe: bool = True,
    save_hitmap: bool = False,
    save_debug: bool = True,
    watermark: bool = False,
    copy_icons: bool = True,
):
    """Render diagram and save to file. On validation failure, saves as *_FAILED.png.

    Post-processing crop strategy (no bbox_inches='tight'):
    - Raster formats: pixel-based content-aware crop via figrecipe._utils._crop.crop
    - SVG: viewBox adjustment via crop_svg, triggered automatically by the
      patched fig.savefig installed in Diagram.render()
    """
    from pathlib import Path

    import matplotlib.pyplot as plt

    path = Path(path)
    if not path.suffix:
        # The suffix matplotlib would add, so that every name below has it.
        kind = plt.rcParams["savefig.format"]
        path = path.with_name(f"{path.name.rstrip('.')}.{kind}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if copy_icons:
        from ._icon_local import localize_icons

        localize_icons(diagram, path.parent / f"{path.stem}_icons", path.parent)
    fig, ax = diagram.render()
    if fig._figrecipe_diagram_failed:
        path = path.with_stem(f"{path.stem}_FAILED")

    from ..._serializer._clew import record_output

    # Raster: render, crop (and watermark) in memory, write once. SVG is
    # cropped in memory by the patched savefig; PDF is written as is. The
    # output file is never read back (see _save_raster_cropped).
    size_px = None
    if path.suffix.lower() in _RASTER_SUFFIXES:
        size_px = _save_raster_cropped(fig, path, dpi, watermark=watermark)
    else:
        fig.savefig(path, dpi=dpi, facecolor="white")
    if save_recipe and not fig._figrecipe_diagram_failed:
        recipe = save_diagram_recipe(diagram, path.with_suffix(".yaml"), dpi=dpi)
        record_output(recipe)
    if not fig._figrecipe_diagram_failed:
        record_output(path)
    if save_hitmap:
        from ._hitmap import save_diagram_hitmap

        # Colours that name the elements: only pixels can carry them.
        hitmap = path.with_name(f"{path.stem}_hitmap.png")
        save_diagram_hitmap(diagram, hitmap, dpi=dpi)
    if save_debug:
        from ._debug import generate_debug_image

        debug_fig = generate_debug_image(diagram, dpi=dpi)
        debug_path = path.with_stem(path.stem + "_debug")
        if debug_path.suffix.lower() in _RASTER_SUFFIXES:
            _save_raster_cropped(debug_fig, debug_path, dpi)
        else:
            debug_fig.savefig(debug_path, dpi=dpi, facecolor="white")
        plt.close(debug_fig)
    plt.close(fig)
    if fig._figrecipe_diagram_failed:
        logger.error(
            "diagram validation failed; diagnostic saved: %s; %s",
            path.name,
            "; ".join(fig._figrecipe_validation_errors),
        )
        return path
    _log = getattr(logger, "success", logger.info)
    if size_px is None:  # a vector file has no pixels to count
        _log("diagram saved: %s", path.name)
    else:
        w_mm, h_mm = (n / dpi * 25.4 for n in size_px)
        _log("diagram saved: %s [W: %.1fmm, H: %.1fmm]", path.name, w_mm, h_mm)
    return path


# Public backward-compat alias — prefer d.save() at call sites
render_to_file = _render_to_file

__all__ = [
    "diagram_to_dict",
    "diagram_from_dict",
    "save_diagram_recipe",
    "_render_to_file",
    "render_to_file",  # backward-compat alias
]
