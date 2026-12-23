#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recorded calls: list them, show one, change one setting of one."""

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

from ..._host._work import check_call
from ..._recorder._call_artists import find_call, named_calls
from ..._reproducer._core import _reconstruct_call_args
from ._panels import panel_index, panel_key

logger = slogging.getLogger(__name__)


def _signature(call):
    try:
        from figrecipe._signatures import get_signature

        signature = get_signature(call.function)
    except Exception:
        signature = {}
    return {
        "args": signature.get("args", []),
        "kwargs": {
            k: v for k, v in signature.get("kwargs", {}).items() if k != "**kwargs"
        },
    }


def _full(ax_key, call):
    from figrecipe._editor._helpers import to_json_serializable

    return to_json_serializable(
        {
            "function": call.function,
            "ax_key": ax_key,
            "args": call.args,
            "kwargs": call.kwargs,
            "signature": _signature(call),
        }
    )


def _shown(param, value):
    """A colour as ``#rrggbb`` or ``#rrggbbaa``, anything else as it is."""
    from matplotlib.colors import to_hex

    if param != "c" and "color" not in param or value is None:
        return value
    if not isinstance(value, str):
        if param == "c" or len(value) not in (3, 4):
            return value  # one value or colour per point
    elif value in ("none", "auto", "face", "inherit"):
        return value
    try:
        text = to_hex(value, keep_alpha=True)
    except (TypeError, ValueError):
        return value
    return text[:7] if text.endswith("ff") else text


def _for_the_panel(name, call, ax_index):
    """What the Details panel shows of one call and what it may change."""
    from figrecipe._editor._call_overrides import EDITABLE, is_editable
    from figrecipe._editor._helpers import to_json_serializable

    # Values given per point are drawn with a colour map; one colour does not
    # go with them.
    mapped = call.function == "scatter" and ("c" in call.kwargs or len(call.args) > 3)
    return {
        "call_id": name,
        "method": call.function,
        "ax_index": ax_index,
        "kwargs": {
            param: _shown(param, value)
            for param, value in to_json_serializable(call.kwargs).items()
        },
        "editable": [p for p in call.kwargs if is_editable(call.function, p)],
        "takes_color": call.function in EDITABLE and not mapped,
    }


def _may_change(call, param):
    """A setting the canvas shows, or one the recipe already has."""
    from figrecipe._editor._call_overrides import is_editable

    if call.function in ("diagram", "schematic") or param in call.kwargs:
        return True
    return is_editable(call.function, param)


def handle_calls(request, editor):
    """GET /calls -- all calls by name; with ``ax_index`` the list of one panel."""
    record = getattr(editor.fig, "record", None)
    if "ax_index" not in request.GET:
        return JsonResponse(
            {name: _full(*found) for name, found in named_calls(record).items()}
        )
    ax_index = panel_index(request)
    key = panel_key(editor.fig, ax_index)
    return JsonResponse(
        {
            "calls": [
                _for_the_panel(name, call, ax_index)
                for name, (ax_key, call) in named_calls(record).items()
                if ax_key == key
            ]
        }
    )


def handle_single_call(request, editor, call_id):
    """GET /call/<call_id> -- get one recorded call's data."""
    found = find_call(getattr(editor.fig, "record", None), call_id)
    if found is None:
        return JsonResponse({"error": f"Call {call_id} not found"}, status=404)
    return JsonResponse({"call_id": call_id, **_full(*found)})


def handle_update_call(request, editor):
    """POST /update_call -- change a call parameter and re-render."""
    from figrecipe._editor._helpers import render_with_overrides, to_json_serializable

    from .core import _persist_recipe_snapshot, _regen_hitmap

    data = json.loads(request.body) if request.body else {}
    name = data.get("call_id")
    param = data.get("param")
    value = data.get("value")

    if not name or not param:
        return JsonResponse({"error": "Missing call_id or param"}, status=400)

    record = getattr(editor.fig, "record", None)
    found = find_call(record, name)
    if found is None:
        return JsonResponse({"error": f"Call {name} not found"}, status=404)
    call = found[1]
    if not _may_change(call, param):
        return JsonResponse(
            {
                "error": f"'{param}' of a {call.function} cannot be changed here. "
                "Nothing was saved."
            },
            status=400,
        )
    # An id that is not a name of its own means the first call that has it.
    name = next(n for n, (_, c) in named_calls(record).items() if c is call)

    before, overrides = (
        dict(call.kwargs),
        dict(editor.style_overrides.get_call_overrides(name)),
    )
    editor.style_overrides.set_call_override(name, param, value)
    if call.function not in ("diagram", "schematic"):
        if value is None or value == "" or value == "null":
            call.kwargs.pop(param, None)
        else:
            call.kwargs[param] = value

    try:
        check_call(call.function, *_reconstruct_call_args(call, {}, False))
        img, bboxes, size = render_with_overrides(
            editor.fig, editor.get_effective_style(), editor.dark_mode
        )
        _regen_hitmap(editor, size)
    except Exception as e:
        # The figure must stay drawable: take the setting back.
        call.kwargs.clear()
        call.kwargs.update(before)
        editor.style_overrides.call_overrides[name] = overrides
        if isinstance(e, (TypeError, ValueError)):
            return JsonResponse({"error": str(e)}, status=400)
        logger.exception("[FigRecipe] update_call re-render failed")
        return JsonResponse({"error": f"Re-render failed: {str(e)}"}, status=500)

    return JsonResponse(
        {
            "success": True,
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
            "call_id": name,
            "param": param,
            "value": value,
            "has_call_overrides": editor.style_overrides.has_call_overrides(),
            "updated_call": {"kwargs": to_json_serializable(call.kwargs)},
            "saved": _persist_recipe_snapshot(editor, img),
        }
    )


# EOF
