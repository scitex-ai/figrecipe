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
    "fill_between": ("x", "y"),
    "errorbar": ("x", "y"),
    "bar": ("x", "height"),
    "barh": ("y", "width"),
    "hist": ("x",),
}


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
    for index, arg in enumerate(call.args):
        name = names[index] if index < len(names) else None
        if name is None:
            if call.function in ARG_NAMES or not isinstance(arg, dict):
                continue
            name = arg.get("name", f"arg{index}")
        value = _recorded_value(arg)
        if value is not None:
            call_data[name] = value

    # Extract relevant kwargs
    for key in ("c", "s", "yerr", "xerr", "weights", "bins"):
        if key in call.kwargs:
            val = call.kwargs[key]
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
