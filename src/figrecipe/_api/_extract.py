#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Data extraction helpers for the public API."""

from typing import Any, Dict, Set, Tuple

import numpy as np

# Decoration functions to skip when extracting data
DECORATION_FUNCS: Set[str] = {
    "set_xlabel",
    "set_ylabel",
    "set_title",
    "set_xlim",
    "set_ylim",
    "legend",
    "grid",
    "axhline",
    "axvline",
    "text",
    "annotate",
}


#: What the leading arguments of a plot are called in the result. A plot that is
#: not listed keeps the names the recorder gave its arguments.
ARG_NAMES: Dict[str, Tuple[str, ...]] = {
    "plot": ("x", "y"),
    "scatter": ("x", "y"),
    "fill_between": ("x", "y", "y2", "where"),
    "fill_betweenx": ("y", "x1", "x2", "where"),
    "errorbar": ("x", "y", "yerr", "xerr"),
    "bar": ("x", "height"),
    "barh": ("y", "width"),
    "hist": ("x",),
}

_TABLE_COORDINATES = ARG_NAMES.keys()
_KEYWORD_COORDINATES = _TABLE_COORDINATES - {"plot"}
_TABLE_OPTION_NAMES = {"scatter": {"c", "s"}, "hist": {"weights"}}
_KEYWORD_NAMES = {"fill_between": {"y": "y1"}}


def _recorded_value(arg: Any) -> Any:
    """The data of one recorded argument, wherever the record keeps it.

    A list of arrays (a box plot's groups) stays a list, as its members may
    differ in length. ``None`` for a reference to another call's result.
    """
    if isinstance(arg, dict):
        lengths = arg.get("_array_lengths")
        if arg.get("_loaded_array") is not None:
            arg = arg["_loaded_array"]
        elif arg.get("_array") is not None:
            arg = np.array(arg["_array"])
            if lengths:  # one column per group, filled up to the longest
                arg = [arg[:length, i] for i, length in enumerate(lengths)]
        elif isinstance(arg.get("data"), dict):
            return None
        else:
            arg = arg.get("data")
    if arg is None:
        return None
    if isinstance(arg, (list, tuple)):
        groups = [m for m in arg if np.iterable(m) and not isinstance(m, (str, bytes))]
        if len({len(group) for group in groups}) > 1:
            return [np.array(member) for member in arg]
    return to_array(arg)


def to_array(data: Any) -> np.ndarray:
    """Convert data to numpy array, handling YAML types.

    Parameters
    ----------
    data : any
        Data to convert.

    Returns
    -------
    np.ndarray
        Converted numpy array.
    """
    # Handle dict with 'data' key (serialized array format)
    if isinstance(data, dict) or (hasattr(data, "keys") and "data" in data):
        return np.array(data["data"])
    if hasattr(data, "tolist"):  # Already array-like
        return np.array(data)
    return np.array(
        list(data) if hasattr(data, "__iter__") and not isinstance(data, str) else data
    )


def _resolve_table_column(value: Any, table: dict) -> Any:
    """Resolve a recorded column name while preserving ordinary argument values."""
    name = value
    if isinstance(value, np.ndarray) and value.ndim == 0:
        name = value.item()
    if not isinstance(name, str) or name not in table:
        return value
    column = table[name]
    if isinstance(column, dict) and column.keys() == {"__timezone__", "timestamps"}:
        column = column["timestamps"]
    return np.asarray(column)


def extract_call_data(call) -> Dict[str, Any]:
    """Extract data arrays from a single call record.

    Parameters
    ----------
    call : CallRecord
        The call to extract data from.

    Returns
    -------
    dict
        Dictionary with extracted data arrays.
    """
    call_data = {}

    names = ARG_NAMES.get(call.function, ())
    table = call.kwargs.get("data")
    if not isinstance(table, dict) or call.function not in _TABLE_COORDINATES:
        table = {}
    positional_names = (
        (*names, "s", "c") if table and call.function == "scatter" else names
    )

    keep_extra_args = call.function not in ARG_NAMES or call.function == "fill_betweenx"
    for index, arg in enumerate(call.args):
        if index < len(positional_names):
            name = positional_names[index]
            value = _resolve_table_column(_recorded_value(arg), table)
        elif keep_extra_args and isinstance(arg, dict):
            # Keep legacy literal arguments, such as fill_betweenx's step.
            name = arg.get("name", f"arg{index}")
            value = _recorded_value(arg)
        else:
            continue
        if value is not None:
            call_data[name] = value

    if call.function in _KEYWORD_COORDINATES:
        keyword_names = _KEYWORD_NAMES.get(call.function, {})
        for name in names[len(call.args) :]:
            keyword = keyword_names.get(name, name)
            if keyword in call.kwargs:
                value = _resolve_table_column(
                    _recorded_value(call.kwargs[keyword]), table
                )
                if value is not None:
                    call_data[name] = value

    if call.function == "hist" and len(call.args) > 1:
        # Histogram bins describe the grouping, not a column in the input table.
        bins = _recorded_value(call.args[1])
        if isinstance(bins, np.ndarray) and bins.ndim == 0:
            bins = bins.item()
        if bins is not None:
            call_data["bins"] = bins

    # Extract relevant kwargs
    for key in ("c", "s", "yerr", "xerr", "weights", "bins"):
        if key in call.kwargs and key not in names:
            val = call.kwargs[key]
            if key in _TABLE_OPTION_NAMES.get(call.function, ()):
                if val is None and table:
                    continue
                val = _resolve_table_column(val, table)
            if (
                isinstance(val, (list, tuple))
                or hasattr(val, "__iter__")
                and not isinstance(val, str)
            ):
                call_data[key] = to_array(val)
            else:
                call_data[key] = val

    return call_data


__all__ = [
    "DECORATION_FUNCS",
    "to_array",
    "extract_call_data",
]

# EOF
