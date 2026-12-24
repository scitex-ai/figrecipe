#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_rest/_spec_validate.py

"""Strict validation of a declarative figure spec received over the API.

:func:`validate_spec` walks the whole spec BEFORE anything is rendered and
returns a canonical copy built only from checked values; the renderer never
sees the caller's original objects. It refuses:

- any key that is not in the documented schema (top level, ``figure``,
  each axes entry, each plot entry, annotations);
- ``data_file`` and every other way to name a file: data must be inline
  JSON numbers (a string where data is expected is a path or CSV column
  to the renderer, so it is refused), and ``figure.style`` must be one of
  the built-in presets (a path or ``.yaml`` name would be opened);
- plot types outside :data:`figrecipe._api._plot.PLOT_TYPES`;
- matplotlib keywords outside :data:`._spec_values.PLOT_KWARGS`;
- text longer than the caps, and anything over the size caps (values,
  panels, plots, figure size, estimated pixels).

Categorical data (strings as x values) is not accepted; use ``xticks``
``{positions, labels}`` for category names.
"""

from __future__ import annotations

from typing import NamedTuple

from . import _spec_values as v

#: Hard caps for every caller; the public profile narrows values and panels.
MEMBER_MAX_VALUES = 1_000_000
MEMBER_MAX_PANELS = 48
MAX_PLOTS = 200
MAX_ANNOTATIONS = 50
MAX_TICKS = 200
MM_RANGE = (10, 500)
#: Default axes size of the built-in styles, used to estimate an unsized figure.
DEFAULT_AXES_MM = (40, 28)

DECORATION_KEYS = (
    "xlabel", "ylabel", "title", "legend", "grid", "xlim", "ylim",
    "xticks", "yticks", "aspect", "xscale", "yscale",
    "stat_annotations", "annotations",
)  # fmt: skip
TOP_KEYS = {"figure", "plots", "axes", "subplots", "caption", "caption_fontsize"}
FIGURE_KEYS = {"width_mm", "height_mm", "nrows", "ncols", "style", "facecolor"}
AXES_KEYS = {"row", "col", "panel", "plots"}
DATA_KEYS = ("x", "y", "z", "data", "u", "v", "y2", "y_lower", "y_middle", "y_upper")
PLOT_META_KEYS = {"type", "id", "colorbar"}
STAT_KEYS = {"x1", "x2", "y", "text", "p_value", "style"}
TEXT_ANNOTATION_KEYS = {"text", "xy", "fontsize", "ha", "va", "color", "fontweight"}


#: Keys that people try, and the ones that do it.
INSTEAD = {"labels": "xlabel, ylabel and title"}


class ValidSpec(NamedTuple):
    """A checked spec and the figure size it asks for (estimated when unsized)."""

    spec: dict
    width_mm: float
    height_mm: float


class SpecRefused(Exception):
    """The spec failed validation (``limits`` set: a cap, answered 413)."""

    def __init__(self, errors: list, limits: list):
        super().__init__("invalid spec")
        self.errors = errors
        self.limits = limits


def validate_spec(spec, *, max_values=None, max_panels=None) -> ValidSpec:
    """The canonical, checked copy of ``spec``; raises :class:`SpecRefused`.

    ``max_values`` / ``max_panels`` are the caller's caps (the public profile);
    ``None`` means the member hard caps.
    """
    max_values = min(max_values or MEMBER_MAX_VALUES, MEMBER_MAX_VALUES)
    max_panels = min(max_panels or MEMBER_MAX_PANELS, MEMBER_MAX_PANELS)
    p = v.Problems()
    counter = v.Counter()
    out, size = _top(p, spec, counter, max_panels)
    if counter.values > max_values:
        p.over("spec", "too_many_values", f"at most {max_values} data values")
    if p.errors:
        raise SpecRefused(p.errors, [])
    if p.limits:
        raise SpecRefused([], p.limits)
    return ValidSpec(out, *size)


def _unknown(p, field: str, obj: dict, allowed) -> None:
    for key in obj:
        if key not in allowed:
            what = "is not allowed" if key == "data_file" else "is not a known key"
            if key in INSTEAD:
                what += f"; use {INSTEAD[key]}"
            p.add(f"{field}{key}", "unknown_key", f"{key!r} {what}")


def _top(p, spec, counter, max_panels) -> dict:
    if not isinstance(spec, dict):
        p.add("spec", "type", "expected an object")
        return {}, DEFAULT_AXES_MM
    _unknown(p, "", spec, TOP_KEYS | set(DECORATION_KEYS))
    out = {}
    fig, nrows, ncols, size = _figure(p, spec.get("figure", {}), max_panels)
    if fig:
        out["figure"] = fig
    if "axes" in spec and "subplots" in spec:
        p.add("subplots", "conflict", "give either axes or subplots, not both")
    has_axes = "axes" in spec or "subplots" in spec
    if "plots" in spec and has_axes:
        p.add("plots", "conflict", "give either plots (one axes) or axes")
    budget = [MAX_PLOTS]
    if "plots" in spec:
        out["plots"] = _plots(p, "plots", spec["plots"], counter, budget)
    if has_axes:
        key = "axes" if "axes" in spec else "subplots"
        out["axes"] = _axes_list(p, key, spec[key], counter, budget, nrows, ncols)
    out.update(_decorations(p, "", spec, counter))
    if "caption" in spec:
        out["caption"] = v.text(p, "caption", spec["caption"], v.MAX_CAPTION)
    if "caption_fontsize" in spec:
        out["caption_fontsize"] = v.number(
            p, "caption_fontsize", spec["caption_fontsize"], 1, 72
        )
    if not (p.errors or p.limits):
        _something_to_draw(p, spec)
    return out, size


def _something_to_draw(p, spec) -> None:
    """An empty figure is no answer: say what a spec needs."""
    axes = spec.get("axes", spec.get("subplots"))
    parts = [spec, *(a for a in axes if isinstance(a, dict))] if isinstance(axes, list) else [spec]
    drawing = ("plots", "annotations", "stat_annotations")
    if not any(part.get(key) for part in parts for key in drawing):
        p.add(
            "plots",
            "required",
            'the spec draws nothing: give at least one plot, for example '
            '"plots": [{"type": "line", "x": [0, 1, 2], "y": [1, 3, 2]}]',
        )


def _figure(p, fig, max_panels):
    if not isinstance(fig, dict):
        p.add("figure", "type", "expected an object")
        return {}, 1, 1, DEFAULT_AXES_MM
    _unknown(p, "figure.", fig, FIGURE_KEYS)
    out = {}
    nrows = v.integer(p, "figure.nrows", fig.get("nrows", 1), 1, max_panels) or 1
    ncols = v.integer(p, "figure.ncols", fig.get("ncols", 1), 1, max_panels) or 1
    if "nrows" in fig:
        out["nrows"] = nrows
    if "ncols" in fig:
        out["ncols"] = ncols
    if nrows * ncols > max_panels:
        p.over("figure", "too_many_panels", f"at most {max_panels} panels")
    width = DEFAULT_AXES_MM[0] * ncols
    height = DEFAULT_AXES_MM[1] * nrows
    for key in ("width_mm", "height_mm"):
        if key in fig:
            out[key] = v.number(p, f"figure.{key}", fig[key], *MM_RANGE)
    width = out.get("width_mm") or width
    height = out.get("height_mm") or height
    if width > MM_RANGE[1] or height > MM_RANGE[1]:
        p.over(
            "figure",
            "figure_too_large",
            f"the figure would exceed {MM_RANGE[1]} mm; set figure.width_mm/height_mm",
        )
    if "style" in fig:
        out["style"] = v.choice(p, "figure.style", fig["style"], v.built_in_styles())
    if "facecolor" in fig:
        out["facecolor"] = v.color(p, "figure.facecolor", fig["facecolor"])
    return out, nrows, ncols, (float(width), float(height))


def _axes_list(p, field, value, counter, budget, nrows, ncols) -> list:
    if not isinstance(value, list):
        p.add(field, "type", "expected an array of axes")
        return []
    if len(value) > nrows * ncols:
        p.add(field, "too_many", f"at most {nrows * ncols} axes for this grid")
        return []
    out = []
    for i, ax in enumerate(value):
        where = f"{field}[{i}]"
        if not isinstance(ax, dict):
            p.add(where, "type", "expected an object")
            continue
        _unknown(p, f"{where}.", ax, AXES_KEYS | set(DECORATION_KEYS))
        entry = {}
        if "panel" in ax:
            entry["panel"] = _panel(p, f"{where}.panel", ax["panel"], nrows, ncols)
        for key, limit in (("row", nrows), ("col", ncols)):
            if key in ax:
                entry[key] = v.integer(p, f"{where}.{key}", ax[key], 0, limit - 1)
        if "plots" in ax:
            entry["plots"] = _plots(p, f"{where}.plots", ax["plots"], counter, budget)
        entry.update(_decorations(p, f"{where}.", ax, counter))
        out.append(entry)
    return out


def _panel(p, field, value, nrows, ncols):
    parts = value.split(",") if isinstance(value, str) and len(value) <= 9 else []
    if not 1 <= len(parts) <= 2 or not all(s.strip().isdigit() for s in parts):
        p.add(field, "invalid", 'expected "row,col"')
        return None
    row = int(parts[0])
    col = int(parts[1]) if len(parts) == 2 else 0
    if row >= nrows or col >= ncols:
        p.add(field, "range", "outside the figure grid")
        return None
    return f"{row},{col}"


def _plots(p, field, value, counter, budget) -> list:
    from .._api._plot import PLOT_TYPES

    if not isinstance(value, list):
        p.add(field, "type", "expected an array of plots")
        return []
    budget[0] -= len(value)
    if budget[0] < 0:
        p.over(field, "too_many_plots", f"at most {MAX_PLOTS} plots in a figure")
        return []
    out = []
    for i, plot in enumerate(value):
        where = f"{field}[{i}]"
        if not isinstance(plot, dict):
            p.add(where, "type", "expected an object")
            continue
        entry = {}
        for key, item in plot.items():
            at = f"{where}.{key}"
            if key == "type":
                entry[key] = v.choice(p, at, item, tuple(PLOT_TYPES))
            elif key == "id":
                entry[key] = v.text(p, at, item, 64)
            elif key == "colorbar":
                entry[key] = v.boolean(p, at, item)
            elif key in DATA_KEYS:
                entry[key] = v.data(p, at, item, counter)
            elif key in v.PLOT_KWARGS:
                entry[key] = v.PLOT_KWARGS[key](p, at, item, counter)
            else:
                what = (
                    "is not allowed" if key == "data_file" else "is not an allowed key"
                )
                p.add(at, "unknown_key", f"{key!r} {what}")
        out.append(entry)
    return out


def _decorations(p, prefix, spec, counter) -> dict:
    out = {}
    for key in ("xlabel", "ylabel", "title"):
        if key in spec:
            out[key] = v.text(p, prefix + key, spec[key])
    for key in ("legend", "grid"):
        if key in spec:
            out[key] = v.boolean(p, prefix + key, spec[key])
    for key in ("xlim", "ylim"):
        if key in spec:
            out[key] = v.pair(p, prefix + key, spec[key])
    for key in ("xscale", "yscale"):
        if key in spec:
            out[key] = v.choice(p, prefix + key, spec[key], v.SCALES)
    if "aspect" in spec:
        aspect = spec["aspect"]
        out["aspect"] = (
            v.number(p, prefix + "aspect", aspect, 1e-6, 1e6)
            if v.is_number(aspect)
            else v.choice(p, prefix + "aspect", aspect, ("auto", "equal"))
        )
    for key in ("xticks", "yticks"):
        if key in spec:
            out[key] = _ticks(p, prefix + key, spec[key], counter)
    if "stat_annotations" in spec:
        out["stat_annotations"] = _stat_annotations(
            p, prefix + "stat_annotations", spec["stat_annotations"]
        )
    if "annotations" in spec:
        out["annotations"] = _text_annotations(
            p, prefix + "annotations", spec["annotations"]
        )
    return out


def _ticks(p, field, value, counter):
    if isinstance(value, dict):
        _unknown(p, f"{field}.", value, {"positions", "labels"})
        out = {}
        if "positions" in value:
            out["positions"] = _tick_positions(
                p, f"{field}.positions", value["positions"], counter
            )
        if "labels" in value:
            out["labels"] = v.texts(p, f"{field}.labels", value["labels"], MAX_TICKS)
        return out
    return _tick_positions(p, field, value, counter)


def _tick_positions(p, field, value, counter):
    if not isinstance(value, list) or len(value) > MAX_TICKS:
        p.add(field, "type", f"expected an array of at most {MAX_TICKS} numbers")
        return None
    out = v.data(p, field, value, counter)
    if out is not None and any(not isinstance(x, float) for x in out):
        p.add(field, "type", "tick positions must be numbers")
        return None
    return out


def _entries(p, field, value):
    if not isinstance(value, list) or len(value) > MAX_ANNOTATIONS:
        p.add(field, "type", f"expected an array of at most {MAX_ANNOTATIONS} objects")
        return []
    for i, ann in enumerate(value):
        if isinstance(ann, dict):
            yield f"{field}[{i}]", ann
        else:
            p.add(f"{field}[{i}]", "type", "expected an object")


def _stat_annotations(p, field, value) -> list:
    out = []
    for where, ann in _entries(p, field, value):
        _unknown(p, f"{where}.", ann, STAT_KEYS)
        entry = {}
        for key in ("x1", "x2", "y"):
            if key in ann:
                entry[key] = v.number(p, f"{where}.{key}", ann[key], -v._BIG, v._BIG)
        if "text" in ann:
            entry["text"] = v.text(p, f"{where}.text", ann["text"], 40)
        if "p_value" in ann:
            entry["p_value"] = v.number(p, f"{where}.p_value", ann["p_value"], 0, 1)
        if "style" in ann:
            entry["style"] = v.choice(p, f"{where}.style", ann["style"], v.STAT_STYLES)
        out.append(entry)
    return out


def _text_annotations(p, field, value) -> list:
    out = []
    for where, ann in _entries(p, field, value):
        _unknown(p, f"{where}.", ann, TEXT_ANNOTATION_KEYS)
        entry = {}
        if "text" in ann:
            entry["text"] = v.text(p, f"{where}.text", ann["text"])
        if "xy" in ann:
            entry["xy"] = v.pair(p, f"{where}.xy", ann["xy"])
        if "fontsize" in ann:
            entry["fontsize"] = v.number(p, f"{where}.fontsize", ann["fontsize"], 1, 72)
        if "ha" in ann:
            entry["ha"] = v.choice(p, f"{where}.ha", ann["ha"], v.HALIGN)
        if "va" in ann:
            entry["va"] = v.choice(p, f"{where}.va", ann["va"], v.VALIGN)
        if "color" in ann:
            entry["color"] = v.color(p, f"{where}.color", ann["color"])
        if "fontweight" in ann:
            entry["fontweight"] = v.choice(
                p, f"{where}.fontweight", ann["fontweight"], v.FONTWEIGHTS
            )
        out.append(entry)
    return out


def render_form(spec: dict) -> dict:
    """A copy of a canonical spec ready for the renderer: ``null`` -> NaN.

    ``np.array([1.0, None])`` is an object array that matplotlib cannot plot;
    NaN is the value it skips.
    """
    if isinstance(spec, dict):
        return {k: render_form(x) for k, x in spec.items()}
    if isinstance(spec, list):
        return [float("nan") if x is None else render_form(x) for x in spec]
    return spec


# EOF
