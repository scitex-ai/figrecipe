#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Helper functions for RecordingAxes."""

from typing import Any, Dict, Iterable, Optional

# Methods that support clip_on parameter (plotting methods, not decoration methods)
CLIP_ON_SUPPORTED_METHODS = {
    "plot",
    "scatter",
    "bar",
    "barh",
    "hist",
    "step",
    "fill",
    "fill_between",
    "fill_betweenx",
    "errorbar",
    "axhline",
    "axvline",
    "axhspan",
    "axvspan",
    "hlines",
    "vlines",
    "quiver",
    "hexbin",
    "pcolormesh",
    "pcolor",
    "imshow",
    "matshow",
    "spy",
    "tripcolor",
    "tricontour",
    "tricontourf",
    "triplot",
    "stackplot",
    "stairs",
    "broken_barh",
    "eventplot",
    "ecdf",
    "magnitude_spectrum",
    "angle_spectrum",
    "phase_spectrum",
    "psd",
    "csd",
    "cohere",
    "specgram",
    "acorr",
    "xcorr",
    # NOTE: stem, streamplot, and contour are NOT included - they do not support clip_on
}


def inject_clip_on_from_style(kwargs: dict, method_name: str = None) -> dict:
    """Inject clip_on=False if style dictates (marks ON a limit stay whole).

    Callers pass the result to ``styles._clipping.note_styled_clip``: a call
    that a limit cuts is clipped again once the limits are final.

    Parameters
    ----------
    kwargs : dict
        Keyword arguments to augment.
    method_name : str, optional
        Name of the plotting method. If provided, only inject for methods
        that support clip_on parameter.

    Returns
    -------
    dict
        Updated kwargs with clip_on=False if applicable.
    """
    from ..styles._style_loader import _STYLE_CACHE

    # Only inject for methods that support clip_on
    if method_name is not None and method_name not in CLIP_ON_SUPPORTED_METHODS:
        return kwargs

    if "clip_on" not in kwargs and _STYLE_CACHE is not None:
        behavior = _STYLE_CACHE.get("behavior", {})
        if behavior.get("clip_on") is False:
            kwargs["clip_on"] = False
    return kwargs


def _resolve_signal_linewidth_token(kwargs: dict) -> dict:
    """Resolve the special ``linewidth="signal"`` / ``lw="signal"`` token.

    ``"signal"`` maps to the SCITEX style's thin signal-trace width
    (``lines.signal_linewidth_mm``, ~0.12mm) converted to points. Numeric
    linewidths pass through untouched. The token is resolved to a number
    *before* the call is recorded, so recipe replay stays faithful (no
    figrecipe-specific token leaks into the recorded kwargs).
    """
    from .._utils._units import mm_to_pt
    from ..styles._style_loader import _STYLE_CACHE

    for key in ("linewidth", "lw"):
        if kwargs.get(key) == "signal":
            signal_mm = 0.12
            if _STYLE_CACHE is not None:
                lines = _STYLE_CACHE.get("lines", {})
                signal_mm = lines.get(
                    "signal_linewidth_mm", lines.get("trace_mm", 0.12)
                )
            kwargs[key] = mm_to_pt(signal_mm)
    return kwargs


def inject_method_defaults(kwargs: dict, method_name: str) -> dict:
    """Inject method-specific defaults from SCITEX style.

    Parameters
    ----------
    kwargs : dict
        Keyword arguments to augment.
    method_name : str
        Name of the plotting method.

    Returns
    -------
    dict
        Updated kwargs with style defaults applied.
    """
    from ..styles._style_loader import _STYLE_CACHE

    # Special linewidth token works regardless of whether a style is loaded
    # (falls back to 0.12mm) and applies to every wrapped plotting method.
    kwargs = _resolve_signal_linewidth_token(kwargs)

    if _STYLE_CACHE is None:
        return kwargs

    if method_name == "fill_between" or method_name == "fill_betweenx":
        fb_style = _STYLE_CACHE.get("fill_between", {})
        if "edgecolor" not in kwargs:
            edgecolor = fb_style.get("edgecolor", "none")
            kwargs["edgecolor"] = edgecolor
        if "alpha" not in kwargs:
            alpha = fb_style.get("alpha")
            if alpha is not None:
                kwargs["alpha"] = alpha

    elif method_name == "eventplot":
        ep_style = _STYLE_CACHE.get("eventplot", {})
        from .._utils._units import mm_to_pt

        if "linewidths" not in kwargs:
            lw_mm = ep_style.get("linewidth_mm", 0.12)
            kwargs["linewidths"] = mm_to_pt(lw_mm)
        if "linelengths" not in kwargs:
            ll = ep_style.get("linelength", 0.5)
            kwargs["linelengths"] = ll

    return kwargs


def args_have_fmt_color(args: tuple) -> bool:
    """Check if args contain a matplotlib fmt string with color specifier."""
    color_codes = set("bgrcmykw")
    for arg in args:
        if isinstance(arg, str) and len(arg) >= 1 and len(arg) <= 4:
            if arg[0] in color_codes:
                return True
    return False


def extract_color_from_result(method_name: str, result) -> Optional[str]:
    """Extract actual color used from plot result."""
    try:
        if method_name == "plot":
            if result and hasattr(result[0], "get_color"):
                return result[0].get_color()
        elif method_name == "scatter":
            if hasattr(result, "get_facecolor"):
                fc = result.get_facecolor()
                if len(fc) > 0:
                    import matplotlib.colors as mcolors

                    return mcolors.to_hex(fc[0])
        elif method_name in ("bar", "barh"):
            if hasattr(result, "patches") and result.patches:
                fc = result.patches[0].get_facecolor()
                import matplotlib.colors as mcolors

                return mcolors.to_hex(fc)
        elif method_name == "step":
            if result and hasattr(result[0], "get_color"):
                return result[0].get_color()
        elif method_name == "ecdf":
            if result and hasattr(result, "get_color"):
                return result.get_color()
        elif method_name == "fill_between":
            if hasattr(result, "get_facecolor"):
                fc = result.get_facecolor()
                if len(fc) > 0:
                    import matplotlib.colors as mcolors

                    return mcolors.to_hex(fc[0])
        elif method_name == "stem":
            # StemContainer has markerline, stemlines, baseline
            if hasattr(result, "markerline"):
                color = result.markerline.get_color()
                import matplotlib.colors as mcolors

                return mcolors.to_hex(color)
    except Exception:
        pass
    return None


def process_result_refs_in_args(
    args: tuple,
    method_name: str,
    result_refs: Dict[int, str],
    referencing_methods: set,
) -> tuple:
    """Process args to replace matplotlib objects with references."""
    if method_name not in referencing_methods:
        return args

    import builtins

    processed = []
    for arg in args:
        obj_id = builtins.id(arg)
        if obj_id in result_refs:
            processed.append({"__ref__": result_refs[obj_id]})
        else:
            processed.append(arg)
    return tuple(processed)


def _snapshot_named_columns(table: Any, keys: Iterable[Any]) -> dict:
    """Snapshot the table columns a plotting call can look up by name."""
    import numpy as np

    from .._recorder._utils import _timezone_name

    columns = {}
    for key in keys:
        if isinstance(key, str) and key in table.columns and key not in columns:
            column = table[key]
            timezone = getattr(getattr(column, "dtype", None), "tz", None)
            if timezone is not None:
                columns[key] = {
                    "__timezone__": _timezone_name(timezone),
                    "timestamps": [value.isoformat() for value in column],
                }
                continue
            values = np.asarray(column)
            if values.dtype.kind == "M":
                # Nanosecond arrays otherwise become plain integers via tolist().
                values = values.astype("datetime64[us]")
            columns[key] = values.tolist()
    return columns


def _scatter_data_keys(args: tuple, kwargs: dict) -> Iterable[Any]:
    """Select the scatter arguments Matplotlib can look up in its data mapping."""
    from inspect import signature

    from matplotlib.axes import Axes

    positional = signature(Axes.scatter).bind_partial(None, *args).arguments
    names = (
        "x",
        "y",
        "s",
        "c",
        "linewidths",
        "edgecolors",
        "facecolor",
        "facecolors",
        "color",
    )
    return (kwargs.get(name, positional.get(name)) for name in names)


def snapshot_named_bar_data(args: tuple, kwargs: dict) -> None:
    """Keep columns that Matplotlib resolves through data, including styling."""
    table = kwargs.get("data")
    if hasattr(table, "columns"):
        kwargs["data"] = _snapshot_named_columns(table, (*args, *kwargs.values()))


# Matplotlib resolves only these arguments through the data mapping, in
# positional order. Labels and styling are passed through as literals.
_UNCERTAINTY_DATA_ARGS = {
    "errorbar": ("x", "y", "yerr", "xerr"),
    "fill_between": ("x", "y1", "y2", "where"),
    "fill_betweenx": ("y", "x1", "x2", "where"),
}


def record_call_with_color_capture(
    recorder,
    position: tuple,
    method_name: str,
    args: tuple,
    kwargs: dict,
    result,
    call_id: Optional[str],
    result_refs: Dict[int, str],
    referencing_methods: set,
    referenceable_methods: set,
    artist_refs: Optional[Dict[int, tuple]] = None,
) -> Any:
    """Record a call with resolved artist properties and result references.

    ``artist_refs`` is the owning RecordingAxes' ``_artist_refs`` map: this is
    the one funnel every recorded method passes through WITH its live result, so
    it is where the artists a call created are noted, for the save-time
    reconcile that drops calls whose artists left the figure (card
    figrecipe-recipe-keeps-artists-removed-before-save-20260906).
    """
    recorded_kwargs = kwargs.copy()
    if method_name in ("set_xlabel", "set_ylabel", "set_title"):
        from matplotlib.cbook import is_math_text

        # These setters reuse a Text artist that can predate the save-time
        # rcParams snapshot.
        if (
            not result.get_usetex()
            and result.get_parse_math()
            and is_math_text(result.get_text())
        ):
            recorded_kwargs["math_fontfamily"] = result.get_math_fontfamily()

    table = kwargs.get("data")
    if hasattr(table, "columns"):
        if method_name == "plot":
            recorded_kwargs["data"] = _snapshot_named_columns(table, args)
        elif method_name == "scatter":
            recorded_kwargs["data"] = _snapshot_named_columns(
                table, _scatter_data_keys(args, kwargs)
            )
        elif method_name == "hist":
            # Matplotlib looks up samples and weights, but keeps literal labels.
            samples = args[0] if args else kwargs.get("x")
            weights = args[4] if len(args) > 4 else kwargs.get("weights")
            recorded_kwargs["data"] = _snapshot_named_columns(table, (samples, weights))
        elif method_name in _UNCERTAINTY_DATA_ARGS:
            names = _UNCERTAINTY_DATA_ARGS[method_name]
            keys = (*args[: len(names)], *(kwargs.get(name) for name in names))
            recorded_kwargs["data"] = _snapshot_named_columns(table, keys)
    if method_name == "barh":
        snapshot_named_bar_data(args, recorded_kwargs)

    # Capture colors for methods using color cycle
    if method_name in (
        "plot",
        "scatter",
        "bar",
        "barh",
        "step",
        "ecdf",
        "fill_between",
        "stem",
    ):
        has_fmt_color = args_have_fmt_color(args)
        if (
            "color" not in recorded_kwargs
            and "c" not in recorded_kwargs
            and not has_fmt_color
        ):
            actual_color = extract_color_from_result(method_name, result)
            if actual_color is not None:
                recorded_kwargs["color"] = actual_color

        if method_name == "fill_between" and "edgecolor" not in recorded_kwargs:
            if hasattr(result, "get_edgecolor"):
                ec = result.get_edgecolor()
                if len(ec) == 0:
                    recorded_kwargs["edgecolor"] = "none"

    # Process args for result references
    processed_args = process_result_refs_in_args(
        args, method_name, result_refs, referencing_methods
    )

    call_record = recorder.record_call(
        ax_position=position,
        method_name=method_name,
        args=processed_args,
        kwargs=recorded_kwargs,
        call_id=call_id,
    )

    # Store result reference if applicable
    if method_name in referenceable_methods:
        import builtins

        result_refs[builtins.id(result)] = call_record.id

    # Note the artists this call created (weakly), so the save path can tell
    # whether the figure still holds them. The RECORD is the key, not its id:
    # an id is the user's own `id=` kwarg when they pass one, so calls can
    # share it (see note_call_artists).
    from .._recorder._artists import note_call_artists

    note_call_artists(artist_refs, method_name, call_record, result)

    return call_record


def build_recording_wrapper(axes, method_name: str, method: callable):
    """Create a wrapper function that records the call."""
    from .._host._work import check_call

    def wrapper(
        *args,
        id: Optional[str] = None,
        track: bool = True,
        stats: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        from ..styles._internal import resolve_colors_in_kwargs

        kwargs = resolve_colors_in_kwargs(kwargs)
        own_clip = "clip_on" in kwargs
        kwargs = inject_clip_on_from_style(kwargs, method_name)
        styled_clip = not own_clip and "clip_on" in kwargs
        kwargs = inject_method_defaults(kwargs, method_name)

        check_call(method_name, args, kwargs)
        plot_args, plot_kwargs = args, kwargs
        if method_name == "scatter":
            from ..styles._style_applier import apply_scatter_size

            plot_args, plot_kwargs = apply_scatter_size(axes._ax, args, kwargs)
        result = method(*plot_args, **plot_kwargs)
        record = None
        if axes._track and track:
            record_kwargs = kwargs.copy()
            if stats is not None:
                record_kwargs["stats"] = stats
            record_args = args
            if method_name in ("set_xticks", "set_yticks") and args:
                # Read the tick POSITIONS back from the live axis after
                # the call instead of recording the caller's raw arg.
                # matplotlib happily accepts a range/tuple/generator for
                # ``ticks``, none of which the generic arg serializer
                # round-trips (a bare ``range(19)`` degrades to the
                # literal string ``"range(0, 19)"`` and later fails to
                # replay) — the live axis always holds a well-formed
                # numeric array, so recording that is both simpler and
                # axes-consistent with whatever a later
                # set_xticklabels() on this axis will see.
                axis_letter = "x" if method_name == "set_xticks" else "y"
                live_ticks = list(getattr(axes._ax, f"get_{axis_letter}ticks")())
                record_args = (live_ticks,) + tuple(args[1:])
            record = record_call_with_color_capture(
                axes._recorder,
                axes._position,
                method_name,
                record_args,
                record_kwargs,
                result,
                id,
                axes._result_refs,
                axes._RESULT_REFERENCING_METHODS,
                axes._RESULT_REFERENCEABLE_METHODS,
                axes._artist_refs,
            )
        if styled_clip:
            from ..styles._clipping import note_styled_clip

            note_styled_clip(axes._ax, result, record)
        return result

    return wrapper


__all__ = [
    "build_recording_wrapper",
    "inject_clip_on_from_style",
    "inject_method_defaults",
    "args_have_fmt_color",
    "extract_color_from_result",
    "process_result_refs_in_args",
    "record_call_with_color_capture",
]

# EOF
