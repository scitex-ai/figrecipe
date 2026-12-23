#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Legend handlers: where a panel's legend is, and moving or hiding it."""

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

from ._panels import panel_axes, panel_index, panel_key

logger = slogging.getLogger(__name__)

_LOCATIONS = {
    "best": 0,
    "upper right": 1,
    "upper left": 2,
    "lower left": 3,
    "lower right": 4,
    "right": 5,
    "center left": 6,
    "center right": 7,
    "lower center": 8,
    "upper center": 9,
    "center": 10,
}


def _record_location(fig, ax_index, loc, x, y):
    """Write the new place into the recorded legend call. False without one."""
    ax_record = fig.record.axes.get(panel_key(fig, ax_index))
    calls = [c for c in getattr(ax_record, "decorations", ()) if c.function == "legend"]
    if not calls:
        return False
    kwargs = calls[-1].kwargs
    kwargs.pop("bbox_to_anchor", None)
    if loc == "custom":
        kwargs.update(loc="upper left", bbox_to_anchor=[float(x), float(y)])
    else:
        kwargs["loc"] = loc
    return True


def handle_update_legend_position(request, editor):
    from figrecipe._editor._helpers import render_with_overrides

    from .core import _persist_recipe_snapshot

    data = json.loads(request.body) if request.body else {}
    loc = data.get("loc")
    x = data.get("x")
    y = data.get("y")
    visible = data.get("visible")
    ax_index = data.get("ax_index", 0)

    fig = editor.fig
    ax = panel_axes(fig, ax_index)
    if ax is None:
        return JsonResponse({"error": "No axes found"}, status=400)
    legend = ax.get_legend()
    if legend is None:
        return JsonResponse({"error": "No legend found on this axes"}, status=400)
    if loc == "custom" and (x is None or y is None):
        return JsonResponse({"error": "Missing x or y"}, status=400)
    if loc is not None and loc != "custom" and loc not in _LOCATIONS:
        return JsonResponse({"error": f"Unknown location: {loc}"}, status=400)

    try:
        recorded = True
        if visible is not None:
            legend.set_visible(visible)
            editor.style_overrides.manual_overrides["legend_visible"] = visible
            # The recipe format has no place for a hidden legend.
            recorded = bool(visible)

        if loc is not None:
            if loc == "custom":
                legend.set_bbox_to_anchor((float(x), float(y)))
                legend._loc = _LOCATIONS["upper left"]
            else:
                legend._loc = _LOCATIONS[loc]
                legend.set_bbox_to_anchor(None)

            editor.style_overrides.manual_overrides["legend_loc"] = loc
            if loc == "custom":
                editor.style_overrides.manual_overrides["legend_x"] = x
                editor.style_overrides.manual_overrides["legend_y"] = y
            recorded = _record_location(fig, ax_index, loc, x, y) and recorded

        img, bboxes, size = render_with_overrides(
            editor.fig, editor.get_effective_style(), editor.dark_mode
        )
        return JsonResponse(
            {
                "success": True,
                "image": img,
                "bboxes": bboxes,
                "img_size": {"width": size[0], "height": size[1]},
                "saved": _persist_recipe_snapshot(editor, img) and recorded,
                "kept": recorded,
            }
        )
    except Exception as e:
        logger.exception("[FigRecipe] update_legend_position failed")
        return JsonResponse({"error": str(e)}, status=500)


def handle_get_legend_info(request, editor):
    info = {"has_legend": False, "visible": True, "loc": "best", "x": None, "y": None}
    ax = panel_axes(editor.fig, panel_index(request))
    legend = ax.get_legend() if ax is not None else None
    if legend is None:
        return JsonResponse(info)
    info["has_legend"] = True
    info["visible"] = legend.get_visible()
    if isinstance(legend._loc, tuple):
        info.update(loc="custom", x=float(legend._loc[0]), y=float(legend._loc[1]))
    elif legend._bbox_to_anchor is not None:
        # Placed by a point: matplotlib keeps it in pixels, the page wants a
        # share of the axes.
        point = ax.transAxes.inverted().transform(legend.get_bbox_to_anchor().p0)
        info.update(loc="custom", x=float(point[0]), y=float(point[1]))
    else:
        names = {number: name for name, number in _LOCATIONS.items()}
        info["loc"] = names.get(legend._loc, "best")
    return JsonResponse(info)


# EOF
