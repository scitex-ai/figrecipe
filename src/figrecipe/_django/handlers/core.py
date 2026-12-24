#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Core handlers: preview, ping, update, hitmap."""

import json

from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc


try:
    from django.http import JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

logger = slogging.getLogger(__name__)


def _dpi_from_request(request):
    """Parse the canvas display DPI from the request, clamped to a sane range.

    The editor passes its display DPI (``devicePixelRatio * 96``) so the preview
    renders at the canvas's mm scale. Returns None when absent/invalid so the
    renderer falls back to the figure's remembered dpi (then 150).
    """
    raw = request.GET.get("dpi")
    if raw is None:
        return None
    try:
        return max(36, min(600, int(float(raw))))
    except (TypeError, ValueError):
        return None


def _note_live_geometry(fig):
    """Bring the record up to the figure's size and panels before it is written.

    A plot added in the editor can widen the figure and give it another panel.
    ``save_recipe`` writes the record as it is, which still had the first size.
    """
    from figrecipe._api._save_helpers import (
        _capture_axes_bboxes,
        _capture_content_layout,
    )
    from figrecipe._reproducer._mm_compose import is_mm_composed

    record = fig.record
    if is_mm_composed(record):
        return  # its panels carry their places themselves
    record.figsize = tuple(float(v) for v in fig.get_size_inches())
    positions = [ax._position for ax in fig.flat]
    if positions:
        record.nrows = max(row for row, _ in positions) + 1
        record.ncols = max(column for _, column in positions) + 1
    _capture_axes_bboxes(fig)
    _capture_content_layout(fig)


def _on_white(png):
    """The preview has no background, so black text is lost on a dark page."""
    import io

    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    drawn = Image.open(io.BytesIO(png)).convert("RGBA")
    page = Image.new("RGBA", drawn.size, "white")
    out = io.BytesIO()
    Image.alpha_composite(page, drawn).convert("RGB").save(out, "PNG")
    return out.getvalue()


def write_figure_png(editor):
    """The figure of the editor as the picture beside its recipe, for a paper."""
    import io
    from pathlib import Path

    from figrecipe._editor._helpers import render_with_overrides

    from ..._host._project_files import refuse_links, replace_file
    from ..._host._size import fitting_dpi

    target = Path(editor.recipe_path).with_suffix(".png")
    refuse_links(target)
    render_with_overrides(editor.fig, editor.get_effective_style(), editor.dark_mode)
    fig = getattr(editor.fig, "_fig", editor.fig)
    dpi = fitting_dpi(fig.get_size_inches(), 300)
    out = io.BytesIO()
    fig.savefig(out, format="png", dpi=dpi, facecolor=fig.get_facecolor())
    replace_file(target, out.getvalue())
    return target


def keep_grown_page(editor):
    """Save the recipe too when its page grew for the names of the axes.

    A figure of an older version has a page that cuts them. Its picture is drawn
    on the larger page, and the recipe has to give the same one.
    """
    from figrecipe._serializer import load_recipe

    record = getattr(editor.fig, "record", None)
    if record is None or not getattr(record, "figsize", None):
        return
    try:
        saved = load_recipe(editor.recipe_path).figsize
    except Exception as error:
        logger.warning("[FigRecipe] recipe not read again: %s", error)
        return
    grown = [now - was for now, was in zip(record.figsize, saved or ())]
    if any(more > 1e-6 for more in grown):
        _persist_recipe_snapshot(editor)


def _persist_recipe_snapshot(editor, img_b64=None):
    """Write the live record back to the recipe file (YAML + PNG).

    A mutation that adds or changes calls (UI plot, param tweak) must land
    in the recipe, or the YAML keeps stale calls[] and replay diverges from
    the canvas. The PNG beside the YAML is the same render the editor
    previews, so it stops going stale too. Guarded: persistence must never
    fail the mutation itself. Returns True when the YAML write succeeded.

    A link beside the recipe is not written through: nothing is saved then.
    """
    import base64
    from pathlib import Path

    from ..._host._project_files import refuse_links, replace_file
    from ..services import recipe_digest

    if not getattr(editor, "recipe_path", None):
        return False
    if not hasattr(getattr(editor, "fig", None), "save_recipe"):
        return False
    recipe = Path(editor.recipe_path)
    try:
        refuse_links(
            recipe,
            recipe.with_suffix(".png"),
            recipe.with_suffix(".tex"),
            recipe.with_name(f"{recipe.stem}_data"),
        )
        _note_live_geometry(editor.fig)
        editor.fig.save_recipe(editor.recipe_path)
        editor._recipe_digest = recipe_digest(editor.recipe_path)
    except Exception as save_err:
        logger.warning("[FigRecipe] recipe auto-save failed: %s", save_err)
        return False
    if img_b64:
        try:
            picture = base64.b64decode(img_b64)
            if not editor.dark_mode:
                picture = _on_white(picture)
            replace_file(recipe.with_suffix(".png"), picture)
        except Exception as png_err:
            logger.warning("[FigRecipe] recipe PNG refresh failed: %s", png_err)
    return True


def _regen_hitmap(editor, img_size):
    """Regenerate hitmap after any render that changes figure content."""
    from figrecipe._editor._hitmap import generate_hitmap, hitmap_to_base64

    editor._main_img_size = img_size
    hitmap_img, color_map = generate_hitmap(editor.fig, dpi=150, target_size=img_size)
    editor._color_map = color_map
    editor._hitmap_base64 = hitmap_to_base64(hitmap_img)
    editor._hitmap_generated = True


def handle_preview(request, editor):
    from figrecipe._editor._helpers import render_with_overrides

    # Frontend can pass dark_mode to override backend default
    dark = request.GET.get("dark_mode")
    if dark is not None:
        editor.dark_mode = dark == "true"

    # Render at the canvas display DPI (if supplied) so the figure's pixel size
    # matches the editor's mm ruler; remembered on the fig for later re-renders.
    img, bboxes, size = render_with_overrides(
        editor.fig,
        editor.get_effective_style(),
        editor.dark_mode,
        dpi=_dpi_from_request(request),
    )
    return JsonResponse(
        {
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
            "dark_mode": editor.dark_mode,
            # The Figures row tracked indicator reads the live record, so a
            # clew-saved figure shows tracked on every load, no extra endpoint.
            "clew_tracked": bool(
                getattr(getattr(editor.fig, "record", None), "clew_tracked", False)
            ),
        }
    )


def handle_ping(request, editor):
    return JsonResponse({"status": "ok"})


def handle_update(request, editor):
    from figrecipe._editor._helpers import render_with_overrides

    data = json.loads(request.body) if request.body else {}
    editor.overrides.update_manual_overrides(data.get("overrides", {}))

    new_dark = data.get("dark_mode")
    if new_dark is not None and new_dark != editor.dark_mode:
        editor.dark_mode = new_dark

    img, bboxes, size = render_with_overrides(
        editor.fig, editor.get_effective_style(), editor.dark_mode
    )
    return JsonResponse(
        {
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
        }
    )


def handle_hitmap(request, editor):
    if not editor._hitmap_generated:
        from figrecipe._editor._hitmap import generate_hitmap, hitmap_to_base64

        hitmap_img, editor._color_map = generate_hitmap(editor.fig)
        editor._hitmap_base64 = hitmap_to_base64(hitmap_img)
        editor._hitmap_generated = True

    return JsonResponse(
        {"image": editor._hitmap_base64, "color_map": editor._color_map}
    )
