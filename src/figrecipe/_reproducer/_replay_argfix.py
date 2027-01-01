#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Generic argument fixups applied to a recorded call before replay.

Each fixup repairs one way a serialized recipe can fail to replay verbatim:
values that lost their type on the way to YAML, transform objects that could
only be stored as markers, a kwarg whose matplotlib meaning shifted, and legacy
tick recipes whose positions and labels disagree in count.

All of them return :class:`ReplayArgs`, so a fixup can also say "do not make
this call at all" — see ``_tick_heal`` for the case that needs it.
"""

from typing import Any, Dict, List, Tuple

from ._replay_action import ReplayArgs

#: kwargs whose value may be a matplotlib dash spec ``(offset, (on, off, ...))``.
_DASH_KWARGS = ("linestyle", "ls", "dashes")

# Matplotlib previously accepted these Axes.hist options after x and bins.
_LEGACY_HIST_POSITIONAL = (
    "range",
    "density",
    "weights",
    "cumulative",
    "bottom",
    "histtype",
    "align",
    "orientation",
    "rwidth",
    "log",
    "color",
    "label",
    "stacked",
)


def _normalise_dash_spec(value: Any) -> Any:
    """Turn a YAML-round-tripped dash spec back into the tuple matplotlib takes.

    matplotlib accepts ``ls=(0, (6, 4))`` -- an offset and an on/off sequence,
    the documented way to write a custom dash pattern. A recipe stores it as
    ``[0, [6, 4]]`` because YAML has no tuples, and matplotlib rejects the
    list form ("Unrecognized linestyle: [0, [6, 4]]"), so the line replayed
    solid and the figure failed reproducibility validation (measured
    2026-09-02 by scitex-business, reproduced 2026-09-04: MSE 240 on a
    correct figure). Only the two-element ``[number, sequence]`` shape is
    touched; strings ("--"), flat sequences and everything else pass through.
    """
    if (
        isinstance(value, (list, tuple))
        and len(value) == 2
        and isinstance(value[0], (int, float))
        and not isinstance(value[0], bool)
        and isinstance(value[1], (list, tuple))
    ):
        return (value[0], tuple(value[1]))
    return value


def _normalise_dash_patterns(
    method_name: str, args: List[Any], kwargs: Dict[str, Any]
) -> Tuple[List[Any], Dict[str, Any]]:
    """Apply :func:`_normalise_dash_spec` wherever a dash spec can travel."""
    kwargs = {
        k: (_normalise_dash_spec(v) if k in _DASH_KWARGS else v)
        for k, v in kwargs.items()
    }
    if method_name in ("set_linestyle", "set_dashes") and args:
        args = [_normalise_dash_spec(args[0]), *args[1:]]
    return args, kwargs


def _coerce_axis_values(
    method_name: str, args: List[Any], kwargs: Dict[str, Any]
) -> Tuple[List[Any], Dict[str, Any]]:
    """Restore numeric/datetime types that a recipe stored as strings.

    These methods are inherently numeric/datetime, but a recipe may store the
    value as a string -- an ISO datetime (datetime axes) or a stringified
    number like '0' from stale recipes. matplotlib can't convert a raw string
    to axis units on replay ("Failed to convert value(s) to axis units"), so
    coerce it back to datetime/float before reapplying the recorded value.
    """
    from ._axis_coerce import coerce_axis_value

    if method_name in ("set_xlim", "set_ylim", "axvline", "axhline"):
        args = [coerce_axis_value(a) for a in args]
        kwargs = {k: coerce_axis_value(v) for k, v in kwargs.items()}
    return args, kwargs


def _resolve_transform_marker(ax: Any, kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Turn a recorded ``transform`` marker back into a real transform."""
    if "transform" not in kwargs:
        return kwargs

    transform_val = kwargs["transform"]
    if transform_val == "axes":
        kwargs["transform"] = ax.transAxes
    elif transform_val == "data":
        kwargs["transform"] = ax.transData
    elif transform_val == "figure":
        kwargs["transform"] = ax.figure.transFigure
    elif isinstance(transform_val, str):
        # A non-marker stringified transform (e.g. a Bbox/blended transform
        # that the recorder could not serialize as a clean marker). Passing
        # the raw string to matplotlib raises
        # "'str' object has no attribute 'contains_branch_seperately'".
        # Map an axes-bbox transform back to ax.transAxes (the common case,
        # e.g. scalebars drawn in axes fraction); otherwise drop it so the
        # element still draws in the default (data) transform.
        low = transform_val.replace("\n", " ").replace(" ", "")
        if "BboxTransformTo" in transform_val and (
            "x1=1.0" in low or "Affine2D().scale" in transform_val
        ):
            kwargs["transform"] = ax.transAxes
        else:
            kwargs.pop("transform")
    return kwargs


def apply_arg_fixups(
    ax: Any, method_name: str, args: List[Any], kwargs: Dict[str, Any]
) -> ReplayArgs:
    """Repair one recorded call's arguments, or refuse to replay it.

    Returns :class:`ReplayArgs`; the caller MUST honour ``action`` rather than
    only reading ``args``/``kwargs``.
    """
    args, kwargs = _coerce_axis_values(method_name, args, kwargs)
    args, kwargs = _normalise_dash_patterns(method_name, args, kwargs)

    if method_name == "scatter":
        from ..styles._style_applier import apply_scatter_size

        args, kwargs = apply_scatter_size(ax, args, kwargs)

    if method_name == "hist" and 2 < len(args) <= 2 + len(_LEGACY_HIST_POSITIONAL):
        positional_options = dict(zip(_LEGACY_HIST_POSITIONAL, args[2:]))
        if positional_options.keys().isdisjoint(kwargs):
            args = args[:2]
            kwargs.update(positional_options)

    # Axis scale (set_xscale / set_yscale) replays as a generic decoration; warn
    # loudly on an unsupported scale name instead of degrading silently to linear.
    if method_name in ("set_xscale", "set_yscale"):
        from ._axis_scale import warn_if_unsupported_scale

        warn_if_unsupported_scale(method_name, args)

    kwargs = _resolve_transform_marker(ax, kwargs)

    # A callable pie ``autopct`` is recorded as the labels it drew; replay them.
    if method_name == "pie" and isinstance(kwargs.get("autopct"), dict):
        from .._wrappers._pie_helpers import autopct_from_recipe

        kwargs["autopct"] = autopct_from_recipe(kwargs["autopct"])

    # Fix fill_between: 'color' overrides 'edgecolor', use 'facecolor' instead
    if method_name in ("fill_between", "fill_betweenx"):
        if "color" in kwargs and "edgecolor" in kwargs:
            kwargs["facecolor"] = kwargs.pop("color")

    # Legacy recipes whose tick positions/labels counts diverge. This is the one
    # fixup that can return SKIP: labels with no authored positions are dropped
    # rather than pinned onto matplotlib's automatic ticks, because a mislabeled
    # axis reads as data while a bare one reads as broken.
    if method_name in (
        "set_xticks",
        "set_yticks",
        "set_xticklabels",
        "set_yticklabels",
    ):
        from ._tick_heal import heal_tick_call

        return heal_tick_call(ax, method_name, tuple(args), kwargs)

    return ReplayArgs.apply(args=tuple(args), kwargs=kwargs)


__all__ = [
    "apply_arg_fixups",
]
