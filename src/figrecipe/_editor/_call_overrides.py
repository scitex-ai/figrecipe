#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Call-specific override application for element properties.

This is the SINGLE SOURCE OF TRUTH for applying element-level changes.
Both initial render and re-render use this same function through apply_overrides().
"""

from typing import Any, Dict

from matplotlib.figure import Figure

from .._recorder._call_artists import call_of, named_calls


def apply_call_overrides(
    fig: Figure, call_overrides: Dict[str, Dict[str, Any]], record: Any
) -> None:
    """Apply call-specific overrides to figure elements.

    Parameters
    ----------
    fig : Figure
        Matplotlib figure.
    call_overrides : dict
        Mapping from call_id to {param: value} overrides.
    record : FigureRecord
        Recording record to find call metadata.
    """
    axes_list = fig.get_axes()
    names = {name: call for name, (_, call) in named_calls(record).items()}
    for name, params in call_overrides.items():
        call = names.get(name)
        if call is None:
            continue
        if call.function in ("diagram", "schematic"):
            for param, value in params.items():
                _apply_diagram_override(call, param, value)
            continue
        for ax in axes_list:
            for artist in (*ax.lines, *ax.patches, *ax.collections):
                if call_of(artist) is call:
                    for param, value in params.items():
                        apply_to_artist(artist, param, value)


def _apply_diagram_override(call, param, value):
    """Apply override to diagram element by modifying diagram_data in-place.

    Diagram overrides use dotted path params that target specific elements:
    - "boxes.a.fill_color" -> sets boxes[idx_of_a]["fill_color"] = value
    - "boxes.a.title" -> sets boxes[idx_of_a]["title"] = value
    - "arrows.0.color" -> sets arrows[0]["color"] = value
    - "containers.group1.fill_color" -> sets containers[idx]["fill_color"] = value

    The modified diagram_data is picked up on next render when
    Diagram.from_dict(diagram_data) reconstructs the diagram.
    """
    diagram_data = call.kwargs.get("diagram_data") or call.kwargs.get("schematic_data")
    if diagram_data is None:
        return

    # Parse dotted path: "collection.element_id.property"
    parts = param.split(".")
    if len(parts) < 3:
        import warnings

        warnings.warn(
            f"Diagram override param '{param}' must have format "
            "'collection.element_id.property'",
            stacklevel=2,
        )
        return

    collection, element_id, prop = parts[0], parts[1], ".".join(parts[2:])

    if collection == "boxes":
        items = diagram_data.get("boxes", [])
        for item in items:
            if item.get("id") == element_id:
                item[prop] = value
                return
    elif collection == "arrows":
        items = diagram_data.get("arrows", [])
        try:
            idx = int(element_id)
        except ValueError:
            return
        if 0 <= idx < len(items):
            items[idx][prop] = value
    elif collection == "containers":
        items = diagram_data.get("containers", [])
        for item in items:
            if item.get("id") == element_id:
                item[prop] = value
                return


#: Other spellings a recipe may use for a setting.
_SAME = {
    "c": "color",
    "lw": "linewidth",
    "linewidths": "linewidth",
    "ls": "linestyle",
    "linestyles": "linestyle",
    "fc": "facecolor",
    "facecolors": "facecolor",
    "ec": "edgecolor",
    "edgecolors": "edgecolor",
    "ms": "markersize",
    "mfc": "markerfacecolor",
    "mec": "markeredgecolor",
    "mew": "markeredgewidth",
}

_ANY = {"color", "linewidth", "linestyle", "alpha", "label", "zorder", "clip_on"}
_LINE = _ANY | {
    "marker",
    "markersize",
    "markerfacecolor",
    "markeredgecolor",
    "markeredgewidth",
    "drawstyle",
    "fillstyle",
}
_PATCH = _ANY | {"facecolor", "edgecolor", "hatch"}
_FILL = _ANY | {"facecolor", "edgecolor", "hatch"}
_SCATTER = _ANY | {"facecolor", "edgecolor", "s"}

#: Plot functions whose settings can be edited, with the settings that change
#: both the drawing on the canvas and the recipe in the same way.
EDITABLE = {
    "plot": _LINE,
    "step": _LINE,
    "ecdf": _LINE,
    "bar": _PATCH,
    "barh": _PATCH,
    "hist": _PATCH,
    "scatter": _SCATTER,
    "fill_between": _FILL,
    "fill_betweenx": _FILL,
}


def is_editable(function: str, param: str) -> bool:
    """True when a changed ``param`` of ``function`` shows on the canvas."""
    return _SAME.get(param, param) in EDITABLE.get(function, ())


def names_setting(artist: Any, name: str) -> bool:
    """True when the recorded call of ``artist`` gives this setting itself.

    A style is for everything the author left open.
    """
    call = call_of(artist)
    return call is not None and any(_SAME.get(k, k) == name for k in call.kwargs)


def apply_to_artist(artist: Any, param: str, value: Any) -> None:
    """Set one plot setting on an artist and on its sample in the legend."""
    _set(artist, param, value)
    if _SAME.get(param, param) not in ("label", "s", "zorder", "clip_on"):
        for sample, _ in _legend_entries(artist):
            if sample is not None:
                _set(sample, param, value)


def _set(artist: Any, param: str, value: Any) -> None:
    """Set one plot setting on one artist; other settings are left alone."""
    from matplotlib.collections import Collection
    from matplotlib.lines import Line2D

    name = _SAME.get(param, param)
    if value is None:
        return
    if name == "label":
        _rename(artist, str(value))
    elif name == "s":
        artist.set_sizes(value if hasattr(value, "__len__") else [value])
    elif name == "color" and isinstance(artist, Line2D):
        artist.set_color(value)
    elif name == "color" and isinstance(artist, Collection):
        artist.set_facecolors(value)
    elif name == "color":
        artist.set_facecolor(value)
    elif name in (_LINE if isinstance(artist, Line2D) else _PATCH):
        getattr(artist, f"set_{name}")(value)


def _holder(artist: Any) -> Any:
    """What carries the label: the group of a bar, else the artist."""
    groups = getattr(artist.axes, "containers", ())
    return next((g for g in groups if any(a is artist for a in g)), artist)


def _legend_entries(artist: Any) -> list:
    """``(sample, text)`` of an artist in the legend that is already drawn."""
    legend = artist.axes.get_legend()
    if legend is None:
        return []
    label = _holder(artist).get_label()
    return [
        (sample, text)
        for sample, text in zip(legend.legend_handles, legend.get_texts())
        if text.get_text() == label
    ]


def _rename(artist: Any, label: str) -> None:
    for _, text in _legend_entries(artist):
        text.set_text(label)
    _holder(artist).set_label(label)


__all__ = [
    "EDITABLE",
    "apply_call_overrides",
    "apply_to_artist",
    "is_editable",
    "names_setting",
]

# EOF
