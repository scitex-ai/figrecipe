#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Style/theme handlers."""

import json

from ..._utils._optional import missing_extra
from .._project_access import client_path

try:
    from django.http import JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc


def handle_style(request, editor):
    return JsonResponse(
        {
            "base_style": editor.style_overrides.base_style,
            "programmatic_style": editor.style_overrides.programmatic_style,
            "manual_overrides": editor.style_overrides.manual_overrides,
            "effective_style": editor.get_effective_style(),
            "has_overrides": editor.style_overrides.has_manual_overrides(),
            "manual_timestamp": editor.style_overrides.manual_timestamp,
        }
    )


def handle_overrides(request, editor):
    return JsonResponse(editor.style_overrides.manual_overrides)


def handle_get_theme(request, editor):
    """Get current effective style as YAML content."""
    import io as _io

    from ruamel.yaml import YAML

    style = editor.get_effective_style()
    style_name = style.get("_name", "SCITEX")

    yaml = YAML()
    yaml.default_flow_style = False
    yaml.indent(mapping=2, sequence=4, offset=2)
    stream = _io.StringIO()
    yaml.dump(style, stream)
    return JsonResponse({"name": style_name, "content": stream.getvalue()})


def handle_list_themes(request, editor):
    from figrecipe.styles._style_loader import list_presets

    from .._theme_files import theme_files

    presets = list_presets() + sorted(theme_files(request, editor))
    current = "SCITEX"
    if editor:
        current = editor.get_effective_style().get("_name", "SCITEX")
    return JsonResponse({"themes": presets, "current": current})


def handle_switch_theme(request, editor):
    from figrecipe._editor._helpers import (
        get_form_values_from_style,
        render_with_overrides,
    )
    from figrecipe._reproducer import reproduce_from_record
    from figrecipe.styles._style_loader import (
        _PRESET_ALIASES,
        _deep_merge,
        list_presets,
        load_preset,
    )
    from ruamel.yaml import YAML
    from ruamel.yaml.error import YAMLError

    from ..._host._hosting import HostRefusal
    from ..._host._limits import MAX_RECIPE_BYTES, check_bytes
    from ..._host._project_files import open_named
    from ..._host._tex import check_offered
    from .._theme_files import theme_files

    data = json.loads(request.body) if request.body else {}
    theme_name = data.get("theme")
    if not isinstance(theme_name, str) or not theme_name:
        return JsonResponse({"error": "No theme specified"}, status=400)

    name = theme_name.upper()
    if _PRESET_ALIASES.get(name, name) in list_presets():
        new_style = load_preset(name)
    else:
        new_style = None
        path = theme_files(request, editor).get(name)
        if path is not None:
            try:
                with open_named(path, "r", encoding="utf-8") as stream:
                    text = stream.read(MAX_RECIPE_BYTES + 1)
                check_bytes(len(text), path, MAX_RECIPE_BYTES)
                overrides = YAML(typ="safe").load(text)
                check_offered(overrides)
            except HostRefusal:
                raise  # it says what a host does not offer
            except (OSError, ValueError, YAMLError):
                return JsonResponse({"error": "Could not read theme YAML"}, status=400)
            if not isinstance(overrides, dict):
                return JsonResponse(
                    {"error": "Theme YAML must be a mapping"}, status=400
                )
            new_style = _deep_merge(dict(load_preset("SCITEX")), overrides)
    if new_style is None:
        hosted = getattr(request, "_figrecipe_project", None) is not None
        return JsonResponse({"error": "Unknown theme"}, status=400 if hosted else 404)

    flat_style = dict(new_style)
    flat_style["_name"] = theme_name

    if "colors" in new_style and isinstance(new_style["colors"], dict):
        colors = new_style["colors"]
        if "palette" in colors and colors["palette"] is not None:
            flat_style["color_palette"] = list(colors["palette"])

    if "theme" in flat_style and isinstance(flat_style["theme"], dict):
        flat_style["theme"]["mode"] = "dark" if editor.dark_mode else "light"
    elif editor.dark_mode:
        flat_style["theme"] = {"mode": "dark"}

    editor.style_overrides.base_style = flat_style

    if hasattr(editor.fig, "record") and editor.fig.record is not None:
        editor.fig.record.style = flat_style
        new_fig, _ = reproduce_from_record(editor.fig.record)
        editor.fig = new_fig

    fig = editor.fig
    behavior = new_style.get("behavior", {})
    for ax in fig.get_axes():
        for side, default in [
            ("top", True),
            ("right", True),
            ("bottom", False),
            ("left", False),
        ]:
            ax.spines[side].set_visible(not behavior.get(f"hide_{side}_spine", default))
        if behavior.get("grid", False):
            ax.grid(True, alpha=0.3)
        else:
            ax.grid(False)

    img, bboxes, size = render_with_overrides(
        editor.fig, editor.get_effective_style(), editor.dark_mode
    )
    form_values = get_form_values_from_style(editor.get_effective_style())
    return JsonResponse(
        {
            "success": True,
            "theme": theme_name,
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
            "values": form_values,
        }
    )


def handle_save(request, editor):
    from figrecipe._editor._overrides import save_overrides

    from .core import keep_grown_page, write_figure_png

    data = json.loads(request.body) if request.body else {}
    editor.style_overrides.update_manual_overrides(data.get("overrides", {}))

    if editor.recipe_path:
        path = save_overrides(editor.style_overrides, editor.recipe_path)
        image = None
        if hasattr(getattr(editor, "fig", None), "save_recipe"):
            image = client_path(request, write_figure_png(editor))
            keep_grown_page(editor)
        return JsonResponse(
            {
                "success": True,
                "image_path": image,
                "path": client_path(request, path),
                "has_overrides": editor.style_overrides.has_manual_overrides(),
                "timestamp": editor.style_overrides.manual_timestamp,
            }
        )

    return JsonResponse(
        {
            "success": True,
            "overrides": editor.overrides,
            "has_overrides": editor.style_overrides.has_manual_overrides(),
        }
    )


def handle_restore(request, editor):
    from figrecipe._editor._helpers import render_with_overrides

    editor.style_overrides.clear_manual_overrides()
    if editor.recipe_path:
        # The changes of the look were drawn into the live figure. The recipe
        # has none of them.
        from figrecipe._reproducer._core import reproduce

        editor.fig, _ = reproduce(editor.recipe_path, apply_overrides=False)
        editor._hitmap_generated = False
        editor._color_map = {}

    img, bboxes, size = render_with_overrides(editor.fig, None, editor.dark_mode)
    return JsonResponse(
        {
            "success": True,
            "image": img,
            "bboxes": bboxes,
            "img_size": {"width": size[0], "height": size[1]},
            "original_style": getattr(editor, "style", None),
        }
    )


def handle_diff(request, editor):
    return JsonResponse(
        {
            "diff": editor.style_overrides.get_diff(),
            "has_overrides": editor.style_overrides.has_manual_overrides(),
        }
    )
