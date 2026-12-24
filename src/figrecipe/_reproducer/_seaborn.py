#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Seaborn plot replay for figure reproduction."""

import inspect
from typing import Any

import numpy as np
from matplotlib.axes import Axes

from .._host._hosting import HostRefusal
from .._recorder import CallRecord
from .._utils._random_state import drawn_from
from ._warnings import ReplayFailureWarning


def _table(pd: Any, values: Any, arg_data: dict) -> Any:
    """The table that ``_seaborn._record_table`` kept: values, names, labels."""
    values = np.asarray(values).reshape(arg_data["shape"])
    if "columns" not in arg_data:
        return values
    return pd.DataFrame(
        values,
        index=pd.Index(list(arg_data["index"]), name=arg_data.get("index_name")),
        columns=pd.Index(
            list(arg_data["columns"]), name=arg_data.get("columns_name")
        ),
    )


def replay_seaborn_call(ax: Axes, call: CallRecord) -> Any:
    """Replay a seaborn call on an axes.

    Parameters
    ----------
    ax : Axes
        The matplotlib axes.
    call : CallRecord
        The seaborn call to replay.

    Returns
    -------
    Any
        Result of the seaborn call.
    """
    try:
        import pandas as pd
        import seaborn as sns
    except ImportError:
        import warnings

        warnings.warn("seaborn/pandas required to replay seaborn calls")
        return None

    # Get the seaborn function name (remove "sns." prefix)
    func_name = call.function[4:]  # Remove "sns."
    func = getattr(sns, func_name, None)

    # Only functions that draw on an axes are recorded; every one takes ``ax``.
    if not callable(func) or "ax" not in inspect.signature(func).parameters:
        import warnings

        warnings.warn(f"Seaborn function {func_name} not found")
        return None

    # Reconstruct data from args
    # Args contain column data with "param" field indicating the parameter name
    data_dict = {}
    param_mapping = {}  # Maps param name to column name
    table = None  # the whole table, for calls that name no columns

    from ._reconstruct import reconstruct_value

    for arg_data in call.args:
        param = arg_data.get("param")
        name = arg_data.get("name")
        value = reconstruct_value(arg_data)

        if param == "data":
            table = _table(pd, value, arg_data)
        elif param is not None:
            # This is a DataFrame column
            col_name = name if name else param
            data_dict[col_name] = value
            param_mapping[param] = col_name

    # Build kwargs
    kwargs = call.kwargs.copy()

    random_state = kwargs.get("_random_state")
    for key in kwargs.get("_arrays", ()):
        kwargs[key] = np.array(kwargs[key])

    # Remove internal keys
    internal_keys = [k for k in kwargs.keys() if k.startswith("_")]
    for key in internal_keys:
        kwargs.pop(key, None)

    if table is not None:
        kwargs["data"] = table

    # If we have data columns, create a DataFrame
    if data_dict:
        df = pd.DataFrame(data_dict)
        kwargs["data"] = df

        # Update column name references in kwargs
        for param, col_name in param_mapping.items():
            if param in ["x", "y", "hue", "size", "style", "row", "col"]:
                kwargs[param] = col_name

    # Add the axes
    kwargs["ax"] = ax

    # Convert certain list parameters back to tuples (YAML serializes tuples as lists)
    # seaborn expects a tuple (min, max) for a range, not a list
    for name in ("sizes", "size_norm", "hue_norm"):
        if isinstance(kwargs.get(name), list):
            kwargs[name] = tuple(kwargs[name])

    # Call the seaborn function
    try:
        with drawn_from(random_state):
            return func(**kwargs)
    except HostRefusal:
        raise
    except Exception as e:
        import warnings

        warnings.warn(
            f"Failed to replay sns.{func_name}: {e}", ReplayFailureWarning
        )
        return None


__all__ = ["replay_seaborn_call"]
