#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Legend reproduction with SCITEX styling."""

from typing import Any, Dict, Optional


def _pin_legend_font_families(legend) -> None:
    """Resolve generic families while the recipe's rcParams are still active."""
    from matplotlib import font_manager

    for text in (legend.get_title(), *legend.get_texts()):
        properties = text.get_fontproperties()
        if text.get_usetex() or properties.get_file() is not None:
            continue
        families = []
        for family in properties.get_family():
            if family.lower() in font_manager.font_family_aliases:
                candidate = properties.copy()
                candidate.set_family(family)
                try:
                    path = font_manager.findfont(candidate, fallback_to_default=False)
                except ValueError:
                    continue  # The renderer skips an unavailable fallback too.
                family = font_manager.get_font(path).family_name
            families.append(family)
        if not families:
            path = font_manager.findfont(properties)
            families.append(font_manager.get_font(path).family_name)
        text.set_fontfamily(families)


def replay_legend_call(
    ax,
    call,
    result_cache: Optional[Dict[str, Any]] = None,
) -> Any:
    """Replay legend call with SCITEX styling.

    Parameters
    ----------
    ax : Axes
        The matplotlib axes.
    call : CallRecord
        The legend call to replay.
    result_cache : dict, optional
        Cache for result references.

    Returns
    -------
    Legend or None
        The created legend.
    """
    from ..styles import load_style
    from ._reconstruct import reconstruct_kwargs, reconstruct_value

    if result_cache is None:
        result_cache = {}

    # Reconstruct args and kwargs
    args = [reconstruct_value(arg_data, result_cache) for arg_data in call.args]
    kwargs = reconstruct_kwargs(call.kwargs)

    # Rebuild custom legend handles from their recorded specs, reproducing the
    # original swatch type: a Line2D (colour + marker, e.g. scatter legends) or
    # a Patch (filled rectangle). Older recipes stored only facecolor/edgecolor
    # with no "kind" -> fall through to Patch (back-compat).
    if "_handle_specs" in kwargs:
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch

        handles = []
        for spec in kwargs.pop("_handle_specs"):
            if spec.get("kind") == "line" or "marker" in spec:
                color = spec.get("color", "gray")
                handles.append(
                    Line2D(
                        [],
                        [],
                        color=color,
                        marker=spec.get("marker", "o"),
                        markersize=spec.get("markersize", 6),
                        markerfacecolor=spec.get("markerfacecolor", color),
                        markeredgecolor=spec.get("markeredgecolor", "none"),
                        linestyle=spec.get("linestyle", "none"),
                        linewidth=spec.get("linewidth", 0),
                        label=spec.get("label", ""),
                    )
                )
            else:
                handles.append(
                    Patch(
                        facecolor=spec.get("facecolor", "gray"),
                        edgecolor=spec.get("edgecolor", "black"),
                        label=spec.get("label", ""),
                    )
                )
        kwargs["handles"] = handles

    separate_axis_id = kwargs.pop("_separate_axis_id", None)

    # Drop figrecipe-internal metadata keys (underscore-prefixed) that
    # were recorded for provenance/debugging only and are NOT valid
    # matplotlib legend kwargs (e.g. ``_handler_map_summary``, the safe
    # summary of a dropped non-serializable custom handler_map).
    for meta_key in [k for k in kwargs if isinstance(k, str) and k.startswith("_")]:
        kwargs.pop(meta_key)

    # Create legend
    legend = ax.legend(*args, **kwargs)
    if separate_axis_id is not None:
        from .._wrappers._legend_wrapper import _record_separate_legend

        _record_separate_legend(ax, dict(kwargs), axis_id=separate_axis_id)

    # Apply SCITEX style frame settings
    if legend is not None:
        # Matplotlib looks generic names up at draw time, after replay has
        # restored the caller's rcParams. Keep the actual faces chosen here.
        _pin_legend_font_families(legend)
        style = load_style()
        legend_config = style.get("legend", {})

        frameon = legend_config.get("frameon", True)
        edge_mm = legend_config.get("edge_mm", 0.2)
        edgecolor = legend_config.get("edgecolor", "black")

        if frameon and edge_mm:
            frame = legend.get_frame()
            frame.set_linewidth(edge_mm * 72 / 25.4)  # mm to points
            if edgecolor:
                frame.set_edgecolor(edgecolor)

    return legend


__all__ = ["replay_legend_call"]
