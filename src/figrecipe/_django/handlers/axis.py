#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Axis/label/legend handlers."""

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

from ._panels import panel_axes, panel_index, panel_key, panel_wrapper

logger = slogging.getLogger(__name__)


def _recorded_settings(fig, ax_index, method):
    """The settings of the last recorded call that set this label, without its text."""
    ax_record = fig.record.axes.get(panel_key(fig, ax_index))
    before = [c for c in getattr(ax_record, "decorations", ()) if c.function == method]
    return {k: v for k, v in before[-1].kwargs.items() if k != "label"} if before else {}


def _title(fig, ax, ax_index):
    """The title a change would replace. Axes have three: matplotlib's get_title() reads the one in the center."""
    recorded = _recorded_settings(fig, ax_index, "set_title").get("loc")
    places = dict.fromkeys(filter(None, (recorded, "center", "left", "right")))
    return next(filter(None, (ax.get_title(loc=place) for place in places)), "")


def handle_get_labels(request, editor):
    fig = editor.fig
    ax_index = panel_index(request)
    ax = panel_axes(fig, ax_index)
    labels = {"title": "", "xlabel": "", "ylabel": "", "suptitle": ""}
    if ax is not None:
        labels["title"] = _title(fig, ax, ax_index)
        labels["xlabel"] = ax.get_xlabel()
        labels["ylabel"] = ax.get_ylabel()
    if fig._suptitle:
        labels["suptitle"] = fig._suptitle.get_text()
    return JsonResponse(labels)


def _set_label(fig, ax, ax_index, method, text):
    """Set a label as the recipe draws it: its settings, and those of the call
    that set the label before."""
    import matplotlib as mpl

    from figrecipe.styles._rcparams import apply_recorded_rcparams

    kwargs = _recorded_settings(fig, ax_index, method)
    with mpl.rc_context():
        apply_recorded_rcparams(fig.record.rcparams or {})
        getattr(ax, method)(text, **kwargs)


def handle_update_label(request, editor):
    from figrecipe._editor._helpers import render_with_overrides

    from .core import _persist_recipe_snapshot

    data = json.loads(request.body) if request.body else {}
    label_type = data.get("label_type")
    text = data.get("text", "")
    ax_index = data.get("ax_index", 0)

    if not label_type:
        return JsonResponse({"error": "Missing label_type"}, status=400)

    fig = editor.fig
    ax = panel_wrapper(fig, ax_index)
    if ax is None:
        return JsonResponse({"error": f"Unknown panel: {ax_index}"}, status=400)

    if label_type in ("title", "xlabel", "ylabel"):
        _set_label(fig, ax, ax_index, f"set_{label_type}", text)
    elif label_type == "suptitle":
        if text or fig._suptitle:
            fig.suptitle(text)
    else:
        return JsonResponse({"error": f"Unknown label_type: {label_type}"}, status=400)

    editor.style_overrides.manual_overrides[f"label_{label_type}"] = text
    img, bboxes, size = render_with_overrides(
        editor.fig, editor.get_effective_style(), editor.dark_mode
    )
    return JsonResponse(
        {
            "success": True,
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
            "saved": _persist_recipe_snapshot(editor, img),
        }
    )


def handle_update_axis_type(request, editor):
    import matplotlib

    from figrecipe._editor._helpers import render_with_overrides

    data = json.loads(request.body) if request.body else {}
    axis = data.get("axis")
    axis_type = data.get("type")
    labels = data.get("labels", [])
    ax_index = data.get("ax_index", 0)

    if not axis or not axis_type:
        return JsonResponse({"error": "Missing axis or type"}, status=400)

    fig = editor.fig
    rec_axes = fig.flat
    if not rec_axes:
        return JsonResponse({"error": "No axes found"}, status=400)

    ax = rec_axes[min(ax_index, len(rec_axes) - 1)]

    try:
        if axis == "x":
            if axis_type == "categorical" and labels:
                ax.set_xticks(list(range(len(labels))))
                ax.set_xticklabels(labels)
            else:
                ax.xaxis.set_major_locator(matplotlib.ticker.AutoLocator())
                ax.xaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        elif axis == "y":
            if axis_type == "categorical" and labels:
                ax.set_yticks(list(range(len(labels))))
                ax.set_yticklabels(labels)
            else:
                ax.yaxis.set_major_locator(matplotlib.ticker.AutoLocator())
                ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())

        editor.style_overrides.manual_overrides[f"axis_{axis}_type"] = axis_type
        if labels:
            editor.style_overrides.manual_overrides[f"axis_{axis}_labels"] = labels

        img, bboxes, size = render_with_overrides(
            editor.fig, editor.get_effective_style(), editor.dark_mode
        )
        return JsonResponse(
            {
                "success": True,
                "image": img,
                "bboxes": bboxes,
                "img_size": {"width": size[0], "height": size[1]},
            }
        )
    except Exception as e:
        logger.exception("[FigRecipe] update_axis_type failed")
        return JsonResponse({"error": str(e)}, status=500)


def handle_get_axis_info(request, editor):
    fig = editor.fig
    ax = panel_axes(fig, panel_index(request))
    info = {
        "x_type": "numerical",
        "y_type": "numerical",
        "x_labels": [],
        "y_labels": [],
    }
    if ax is not None:
        x_labels = [t.get_text() for t in ax.get_xticklabels()]
        if x_labels and any(t for t in x_labels):
            info["x_type"] = "categorical"
            info["x_labels"] = x_labels
        y_labels = [t.get_text() for t in ax.get_yticklabels()]
        if y_labels and any(t for t in y_labels):
            info["y_type"] = "categorical"
            info["y_labels"] = y_labels
    return JsonResponse(info)


def handle_get_axes_positions(request, editor):
    fig = editor.fig
    axes = fig.get_axes()
    fig_size_inches = fig.get_size_inches()
    fig_w_mm = fig_size_inches[0] * 25.4
    fig_h_mm = fig_size_inches[1] * 25.4

    positions = {}
    for i, ax in enumerate(axes):
        bbox = ax.get_position()
        positions[f"ax_{i}"] = {
            "index": i,
            "left": round(bbox.x0 * fig_w_mm, 2),
            "top": round((1 - bbox.y1) * fig_h_mm, 2),
            "width": round(bbox.width * fig_w_mm, 2),
            "height": round(bbox.height * fig_h_mm, 2),
        }
    positions["_figsize"] = {
        "width_mm": round(fig_w_mm, 2),
        "height_mm": round(fig_h_mm, 2),
    }
    return JsonResponse(positions)


def handle_update_axes_position(request, editor):
    """Move or resize a panel (axes) on the canvas."""
    from figrecipe._editor._helpers import render_with_overrides

    from .core import _regen_hitmap

    data = json.loads(request.body) if request.body else {}
    ax_index = data.get("ax_index", 0)
    left_mm = data.get("left")
    top_mm = data.get("top")
    width_mm = data.get("width")
    height_mm = data.get("height")

    if any(v is None for v in [left_mm, top_mm, width_mm, height_mm]):
        return JsonResponse({"error": "Missing position values"}, status=400)

    fig = editor.fig
    fig_size_inches = fig.get_size_inches()
    fig_w_mm = fig_size_inches[0] * 25.4
    fig_h_mm = fig_size_inches[1] * 25.4

    if left_mm < 0 or left_mm + width_mm > fig_w_mm:
        return JsonResponse(
            {"error": f"Horizontal out of bounds (0-{fig_w_mm:.1f}mm)"}, status=400
        )
    if top_mm < 0 or top_mm + height_mm > fig_h_mm:
        return JsonResponse(
            {"error": f"Vertical out of bounds (0-{fig_h_mm:.1f}mm)"}, status=400
        )

    left = left_mm / fig_w_mm
    width = width_mm / fig_w_mm
    height = height_mm / fig_h_mm
    bottom = 1 - (top_mm + height_mm) / fig_h_mm

    axes = fig.get_axes()
    if ax_index >= len(axes):
        return JsonResponse({"error": f"Invalid ax_index: {ax_index}"}, status=400)

    try:
        ax = axes[ax_index]
        current_pos = ax.get_position()
        ax.set_position([left, bottom, width, height])

        editor.style_overrides.manual_overrides[f"axes_position_{ax_index}"] = {
            "left_mm": left_mm,
            "top_mm": top_mm,
            "width_mm": width_mm,
            "height_mm": height_mm,
        }

        # Update record if available
        if hasattr(editor.fig, "record"):
            ax_keys = sorted(editor.fig.record.axes.keys())
            matched = None
            for ak in ax_keys:
                ar = editor.fig.record.axes[ak]
                if hasattr(ar, "position_override") and ar.position_override:
                    rp = ar.position_override
                    if (
                        len(rp) >= 4
                        and abs(rp[0] - current_pos.x0) < 0.01
                        and abs(rp[1] - current_pos.y0) < 0.01
                        and abs(rp[2] - current_pos.width) < 0.01
                        and abs(rp[3] - current_pos.height) < 0.01
                    ):
                        matched = ak
                        break
            if matched is None and ax_index < len(ax_keys):
                matched = ax_keys[ax_index]
            if matched:
                editor.fig.record.axes[matched].position_override = [
                    left,
                    bottom,
                    width,
                    height,
                ]

        img, bboxes, size = render_with_overrides(
            editor.fig, editor.get_effective_style(), editor.dark_mode
        )
        _regen_hitmap(editor, size)
        return JsonResponse(
            {
                "success": True,
                "image": img,
                "bboxes": bboxes,
                "img_size": {"width": size[0], "height": size[1]},
                # The recipe format has no place for a moved panel.
                "saved": False,
                "kept": False,
            }
        )
    except Exception as e:
        logger.exception("[FigRecipe] update_axes_position failed")
        return JsonResponse({"error": str(e)}, status=500)
