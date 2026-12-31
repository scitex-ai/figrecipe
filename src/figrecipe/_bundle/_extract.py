#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract spec, style, and data from FigureRecord."""

from typing import Any, Dict

import numpy as np
import pandas as pd

from .._serializer._diagram_icons import ICON_COPIES
from .._utils._reproducible import now_isoformat


def extract_spec_from_record(record) -> Dict[str, Any]:
    """Extract semantic specification from FigureRecord.

    Parameters
    ----------
    record : FigureRecord
        The figure record.

    Returns
    -------
    dict
        Specification dictionary (WHAT to plot).
    """
    spec = {
        "version": "1.0",
        "id": record.id,
        "created": now_isoformat(),
        "figure": {
            "width_inches": record.figsize[0] if record.figsize else None,
            "height_inches": record.figsize[1] if record.figsize else None,
            "dpi": record.dpi,
        },
        "axes": {},
    }

    # Add mm_layout if present
    if hasattr(record, "mm_layout") and record.mm_layout:
        spec["figure"]["mm_layout"] = record.mm_layout

    recipe_only = []
    if record.colorbars:
        recipe_only.append("colorbars")
    if any(ax.subpanels or ax.subpanel_recorders for ax in record.axes.values()):
        recipe_only.append("insets")
    if record.panel_labels:
        recipe_only.append("panel labels")
    if recipe_only:
        spec["recipe_only"] = recipe_only

    # Extract axes specifications
    for ax_key, ax_record in record.axes.items():
        ax_spec = {
            "position": ax_record.position,
            "bbox": ax_record.bbox,
            "traces": [],
        }

        # Extract trace specifications (calls)
        for call in ax_record.calls:
            arrays = dict(_iter_data_arrays(call))
            trace_spec = {
                "id": call.id,
                "function": call.function,
                "data_columns": {name: f"{call.id}_{name}" for name in arrays},
            }
            shapes = {
                name: array.shape for name, array in arrays.items() if array.ndim != 1
            }
            if shapes:
                trace_spec["data_shapes"] = shapes

            # Include non-data kwargs (visual properties go to style)
            kwargs = {}
            if isinstance(call.kwargs, dict):
                for name, value in call.kwargs.items():
                    if name not in ("id", ICON_COPIES):
                        kwargs[name] = value
            else:
                for kwarg in call.kwargs:
                    if kwarg.name not in ("id",):
                        kwargs[kwarg.name] = kwarg.value
            if kwargs:
                trace_spec["kwargs"] = kwargs

            ax_spec["traces"].append(trace_spec)

        # Extract decorations
        decorations = []
        for dec in ax_record.decorations:
            dec_spec = {
                "id": dec.id,
                "function": dec.function,
            }
            if isinstance(dec.kwargs, dict):
                kwargs = {k: v for k, v in dec.kwargs.items() if k != "id"}
            else:
                kwargs = {kw.name: kw.value for kw in dec.kwargs if kw.name != "id"}
            if kwargs:
                dec_spec["kwargs"] = kwargs

            # Include args (e.g., text content, positions)
            args = []
            for arg in dec.args:
                # Args can be dicts or objects
                if isinstance(arg, dict):
                    data = arg.get("data")
                    name = arg.get("name", "data")
                else:
                    data = getattr(arg, "data", None)
                    name = getattr(arg, "name", "data")

                if isinstance(data, (list, np.ndarray)):
                    args.append({"name": name, "type": "data"})
                else:
                    args.append({"name": name, "value": data})
            if args:
                dec_spec["args"] = args

            decorations.append(dec_spec)

        if decorations:
            ax_spec["decorations"] = decorations

        spec["axes"][ax_key] = ax_spec

    return spec


def _iter_data_arrays(call):
    """Yield the recorded positional data shared by the spec and CSV."""
    for arg in call.args:
        if isinstance(arg, dict):
            name = arg.get("name", "data")
            array = arg.get("_array")
            data = arg.get("data")
        else:
            name = getattr(arg, "name", "data")
            array = getattr(arg, "_array", None)
            data = getattr(arg, "data", None)
        if array is not None:
            yield name, np.asanyarray(array)
        elif isinstance(data, (list, np.ndarray)):
            yield name, np.asanyarray(data)


def extract_style_from_record(record) -> Dict[str, Any]:
    """Extract style settings from FigureRecord.

    Parameters
    ----------
    record : FigureRecord
        The figure record.

    Returns
    -------
    dict
        Style dictionary (HOW it looks).
    """
    style = {
        "version": "1.0",
        "global": {},
        "axes": {},
    }

    # Try to get loaded style
    try:
        from ..styles._style_loader import _STYLE_CACHE

        if _STYLE_CACHE is not None:
            style["global"]["preset"] = getattr(_STYLE_CACHE, "_preset_name", None)
    except Exception:
        pass

    # Extract per-axes styles
    for ax_key, ax_record in record.axes.items():
        ax_style = {"traces": {}}

        for call in ax_record.calls:
            trace_style = {}

            # Extract visual properties from kwargs
            visual_props = [
                "color",
                "linewidth",
                "linestyle",
                "marker",
                "markersize",
                "alpha",
                "edgecolor",
                "facecolor",
                "fontsize",
                "fontweight",
            ]
            if isinstance(call.kwargs, dict):
                for name, value in call.kwargs.items():
                    if name in visual_props:
                        trace_style[name] = value
            else:
                for kwarg in call.kwargs:
                    if kwarg.name in visual_props:
                        trace_style[kwarg.name] = kwarg.value

            if trace_style:
                ax_style["traces"][call.id] = trace_style

        if ax_style["traces"]:
            style["axes"][ax_key] = ax_style

    return style


INTEGER_CSV_DTYPES = {
    f"{prefix}{bits}" for prefix in ("Int", "UInt") for bits in (8, 16, 32, 64)
}


def _integer_csv_dtype(array):
    """Keep integer image values exact when a longer CSV column adds blank rows."""
    if array.ndim != 1 and array.dtype.kind in ("i", "u"):
        prefix = "UInt" if array.dtype.kind == "u" else "Int"
        return f"{prefix}{array.dtype.itemsize * 8}"
    return None


def extract_data_from_record(record) -> pd.DataFrame:
    """Extract all data arrays from FigureRecord as DataFrame.

    Parameters
    ----------
    record : FigureRecord
        The figure record.

    Returns
    -------
    pd.DataFrame
        DataFrame with all data columns.
    """
    columns = {
        f"{call.id}_{name}": pd.Series(array.ravel(), dtype=_integer_csv_dtype(array))
        for ax_record in record.axes.values()
        for call in ax_record.calls
        for name, array in _iter_data_arrays(call)
    }
    return pd.DataFrame(columns)
