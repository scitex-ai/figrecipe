"""Render overflowing ink before a requested deterministic content crop."""

import math

from ._save_config import VECTOR_FONT_PARAMS
from ._save_crop import fixed_canvas_bbox, keeps_canvas


def _save_expanded_content_crop(
    fig, image_path, *, dpi, crop_margin_mm, crop_margins_mm, **save_kwargs
):
    """Save an overflowing recorded extent and return crop metadata and bbox.

    In-bounds figures return (None, None), preserving the existing raster crop.
    A post-render crop cannot recover artists clipped by the original canvas.
    The explicit Matplotlib bbox renders those artists without resizing axes.
    """
    from matplotlib.transforms import Bbox

    try:
        from PIL import Image
    except ImportError as exc:
        from .._utils._optional import missing_extra

        raise missing_extra(exc) from exc

    from ._save_helpers import _capture_content_layout

    if fig.record.content_bbox is None:
        _capture_content_layout(fig)
    content = fig.record.content_bbox
    if content is None:
        return None, None
    left, bottom, width, height = map(float, content)
    if not all(math.isfinite(v) for v in (left, bottom, width, height)):
        return None, None
    if width <= 0 or height <= 0:
        return None, None
    if left >= 0 and bottom >= 0 and left + width <= 1 and bottom + height <= 1:
        return None, None

    ml, mr, mt, mb = crop_margins_mm
    if crop_margin_mm is not None:
        ml = mr = mt = mb = crop_margin_mm
    fw, fh = map(float, fig.fig.get_size_inches())
    recorded = Bbox.from_bounds(left * fw, bottom * fh, width * fw, height * fh)
    # Glyph hinting can change physical text extents at the export DPI. Keep
    # the recorded extent as a floor and include actual output-DPI ink too.
    original_dpi = fig.fig.dpi
    try:
        fig.fig.set_dpi(dpi)
        fig.fig.canvas.draw()
        rendered = fig.fig.get_tightbbox(fig.fig.canvas.get_renderer())
    finally:
        fig.fig.set_dpi(original_dpi)
    extent = Bbox.union([recorded, rendered]) if rendered is not None else recorded
    bbox = Bbox.from_extents(
        extent.x0 - ml / 25.4,
        extent.y0 - mb / 25.4,
        extent.x1 + mr / 25.4,
        extent.y1 + mt / 25.4,
    )
    fig.fig.savefig(image_path, dpi=dpi, bbox_inches=bbox, **save_kwargs)
    with Image.open(image_path) as image:
        new_width, new_height = image.size
    return _crop_offset(fig.fig, bbox, dpi, new_width, new_height), bbox


def _crop_offset(mpl_fig, bbox, dpi, new_width, new_height):
    fw, fh = map(float, mpl_fig.get_size_inches())
    return {
        "left": bbox.x0 * dpi,
        "upper": (fh - bbox.y1) * dpi,
        "right": bbox.x1 * dpi,
        "lower": (fh - bbox.y0) * dpi,
        "original_width": fw * dpi,
        "original_height": fh * dpi,
        "new_width": new_width,
        "new_height": new_height,
    }


def _vector_label_extent(fig, path, crop_margin_mm, crop_margins_mm):
    """Expand an inferred mm canvas enough to keep its shared labels on page."""
    if path.suffix.lower()[1:] not in VECTOR_FONT_PARAMS or keeps_canvas(
        getattr(fig, "_mm_layout", None)
    ):
        return None

    from matplotlib.transforms import Bbox

    from .._reproducer._mm_compose import is_mm_composed

    if not is_mm_composed(fig.record):
        return None

    mpl_fig = fig.fig
    labels = [
        getattr(mpl_fig, name, None)
        for name in ("_suptitle", "_supxlabel", "_supylabel")
    ]
    labels = [
        label for label in labels if label and label.get_visible() and label.get_text()
    ]
    if not labels:
        return None

    mpl_fig.draw_without_rendering()
    to_inches = mpl_fig.dpi_scale_trans.inverted()
    extent = Bbox.union(
        [label.get_window_extent().transformed(to_inches) for label in labels]
    )
    canvas = mpl_fig.bbox_inches
    left = extent.x0 < canvas.x0
    bottom = extent.y0 < canvas.y0
    right = extent.x1 > canvas.x1
    top = extent.y1 > canvas.y1
    if not (left or bottom or right or top):
        return None

    ml, mr, mt, mb = (
        crop_margins_mm if crop_margin_mm is None else (crop_margin_mm,) * 4
    )
    return Bbox.from_extents(
        extent.x0 - ml / 25.4 if left else canvas.x0,
        extent.y0 - mb / 25.4 if bottom else canvas.y0,
        extent.x1 + mr / 25.4 if right else canvas.x1,
        extent.y1 + mt / 25.4 if top else canvas.y1,
    )


def save_canvas(
    fig, path, *, use_content_crop, dpi, crop_margin_mm, crop_margins_mm, **kw
):
    """Save ``fig`` to ``path``: overflowing extent when content-cropping, else full canvas.

    Returns ``(crop_offset, bbox)`` from the expanded save, or ``(None, None)``
    when the plain full-canvas save was used (in-bounds figures keep the
    deterministic downstream crop).
    """
    if use_content_crop:
        offset, bbox = _save_expanded_content_crop(
            fig,
            path,
            dpi=dpi,
            crop_margin_mm=crop_margin_mm,
            crop_margins_mm=crop_margins_mm,
            **kw,
        )
        if offset is not None:
            return offset, bbox
    bbox = _vector_label_extent(fig, path, crop_margin_mm, crop_margins_mm)
    if bbox is not None:
        fig.fig.savefig(path, dpi=dpi, bbox_inches=bbox, **kw)
        return _crop_offset(
            fig.fig, bbox, dpi, bbox.width * dpi, bbox.height * dpi
        ), bbox
    fig.fig.savefig(path, dpi=dpi, bbox_inches=fixed_canvas_bbox(fig), **kw)
    return None, None
