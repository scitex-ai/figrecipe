#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Utilities for recorder argument processing."""

import warnings
from typing import Any, Dict, List

import numpy as np


def process_args(
    args: tuple,
    method_name: str,
    get_arg_names_func,
    is_serializable_func,
) -> List[Dict[str, Any]]:
    """Process positional arguments for storage.

    Parameters
    ----------
    args : tuple
        Raw positional arguments.
    method_name : str
        Name of the method.
    get_arg_names_func : callable
        Function to get argument names.
    is_serializable_func : callable
        Function to check serializability.

    Returns
    -------
    list
        Processed args with name and data.
    """
    from .._utils._numpy_io import should_store_inline, to_serializable

    processed = []
    arg_names = get_arg_names_func(method_name, len(args))

    for name, value in zip(arg_names, args):
        processed_arg = _process_single_arg(
            name, value, should_store_inline, to_serializable, is_serializable_func
        )
        processed.append(processed_arg)

    return processed


#: Sequence types that are safe to materialise at record time because reading
#: them does not CONSUME them — iterate twice and you get the same values. They
#: are not list/tuple, so they miss every array branch below and would otherwise
#: reach the ``str(value)`` fallback and be recorded as text.
RE_ITERABLE_SEQUENCES = (range, type({}.keys()), type({}.values()))


class UnrecordableArgumentError(TypeError):
    """An argument cannot be recorded faithfully, and guessing would be worse.

    Raised at RECORD time — the only moment the caller can still fix it — rather
    than letting the value reach the recipe as text that no replay can undo.
    """


class UnrecordableArgumentWarning(UserWarning):
    """An argument is being stored as its TEXT because nothing else is possible.

    Cards figrecipe-recorder-str-fallback-swallows-unserializable-args-20260906:
    a value the recorder cannot serialize was quietly replaced by ``str(value)``,
    so the recipe replays a STRING where the call passed an object — the figure
    is right and its description is wrong, which is the silent half of the
    failure this project exists to prevent. Announcing it at record time is the
    whole fix: the caller is the only one who knows what should be passed
    instead.

    Why a WARNING here and an ERROR for the one-shot iterator
    (:class:`UnrecordableArgumentError`): a generator has no faithful recording
    at all, so continuing would be a lie either way. A text repr, by contrast,
    replays deterministically and is sometimes exactly what the caller passed (a
    string-like object) — refusing outright would break those figures. The defect
    was the SILENCE, so the fix is to speak.
    """


def _refuse_one_shot_iterator(name: str, value: Any) -> None:
    """Refuse a one-shot iterator instead of silently recording its repr.

    A generator / ``map`` / ``filter`` / ``zip`` cannot be recorded faithfully,
    and neither available option is acceptable silently:

    - materialising it here would CONSUME it, so the caller's own plot call
      would receive an exhausted iterator and draw nothing. The recipe would be
      right and the figure empty — we would have broken the picture to fix its
      description.
    - recording ``str(value)`` stores ``<generator object ...>``, which no
      replay can turn back into data. The figure is drawn but not reproducible,
      which is the exact failure figrecipe exists to prevent.

    So we stop and say what to do about it. ``list(...)`` at the call site costs
    the caller one word and makes the argument recordable and re-iterable.
    """
    if isinstance(value, (str, bytes, bytearray)):
        return
    if hasattr(value, "__len__"):
        return
    if not hasattr(value, "__iter__") or not hasattr(value, "__next__"):
        return
    raise UnrecordableArgumentError(
        f"figrecipe cannot record argument {name!r}: it is a one-shot iterator "
        f"({type(value).__name__}), which can be read only once. Recording it "
        f"would either consume the data before your plot draws it, or store an "
        f"unusable placeholder that replay cannot turn back into numbers. "
        f"Wrap it at the call site — e.g. list({name}) — so the values can be "
        f"both plotted and recorded."
    )


def _all_datetime_like(value) -> bool:
    """True if every element is a date/datetime (stdlib, pandas or numpy).

    ``np.asarray`` gives such a list ``object`` dtype, which hides that it is a
    date series; converting explicitly to ``datetime64[ns]`` keeps it data.
    """
    import datetime as _dt

    for item in value:
        if isinstance(item, (np.datetime64, _dt.date, _dt.datetime)):
            continue
        if type(item).__name__ == "Timestamp":  # pandas, without importing it
            continue
        return False
    return True


def _timezone_name(timezone) -> str:
    """Encode an IANA name or fixed offset without storing a host path."""
    from datetime import timezone as fixed_timezone
    from pathlib import PurePath
    from zoneinfo import TZPATH

    name = getattr(timezone, "key", None) or getattr(timezone, "zone", None)
    if (
        isinstance(name, str)
        and not PurePath(name).is_absolute()
        and ".." not in PurePath(name).parts
        and "\\" not in name
    ):
        return name

    # dateutil tzfile objects created by gettz() carry the local zoneinfo file.
    filename = getattr(timezone, "_filename", None)
    if isinstance(filename, str):
        path = PurePath(filename)
        for root in TZPATH:
            if ".." not in path.parts and path.is_relative_to(root):
                return path.relative_to(root).as_posix()

    offset = timezone.utcoffset(None)
    if offset is not None:
        return str(fixed_timezone(offset))

    warnings.warn(
        f"Cannot record timezone of type {type(timezone).__name__}; using UTC.",
        stacklevel=2,
    )
    return "UTC"


def _process_single_arg(
    name: str,
    value: Any,
    should_store_inline,
    to_serializable,
    is_serializable_func,
) -> Dict[str, Any]:
    """Process a single argument value."""
    # Handle result references (e.g., ContourSet for clabel)
    if isinstance(value, dict) and "__ref__" in value:
        return {"name": name, "data": {"__ref__": value["__ref__"]}}

    if isinstance(value, np.ndarray):
        return _process_ndarray(name, value, should_store_inline, to_serializable)

    if hasattr(value, "values"):  # pandas
        arr = np.asarray(value)
        return _process_ndarray(name, arr, should_store_inline, to_serializable)

    if (
        isinstance(value, (list, tuple))
        and len(value) > 0
        and isinstance(value[0], np.ndarray)
    ):
        # List of arrays (e.g., boxplot, violinplot data)
        return _process_array_list(name, value, to_serializable)

    if isinstance(value, (list, tuple)) and len(value) > 0:
        # A list of numbers -- or of dates -- is data and takes the array path.
        # "M"/"m" (datetime64/timedelta64) were missing here, so a one-point
        # date series like ``[np.datetime64("2026-08-08")]`` fell through to
        # the str() fallback and was recorded as the TEXT
        # "[np.datetime64('2026-08-08')]"; replay then failed with "Failed to
        # convert value(s) to axis units" and the figure did not reproduce
        # (measured 2026-09-04; the 58-point array on the same axes replayed
        # fine because ndarrays never took this branch).
        try:
            arr = np.asarray(value)
            if arr.dtype.kind in ("i", "f", "u", "b", "M", "m"):
                return _process_ndarray(name, arr, should_store_inline, to_serializable)
            if arr.dtype.kind == "O" and _all_datetime_like(value):
                arr = np.asarray(value, dtype="datetime64[ns]")
                return _process_ndarray(name, arr, should_store_inline, to_serializable)
        except (ValueError, TypeError):
            pass

    if isinstance(value, RE_ITERABLE_SEQUENCES):
        # `range` (and friends) reach here as themselves, match none of the
        # branches above, and would fall to _process_scalar's str() — recorded
        # as the TEXT "range(0, 10)". Replay then hands matplotlib a string
        # where a format spec is legal, so `ax.plot(range(10), ys)` cannot be
        # saved at all. These types are RE-iterable, so materialising them is
        # free and invisible to the caller; re-dispatch so they take the same
        # proven path as the equivalent list.
        return _process_single_arg(
            name,
            list(value),
            should_store_inline,
            to_serializable,
            is_serializable_func,
        )

    _refuse_one_shot_iterator(name, value)

    # Scalar or other serializable value
    return _process_scalar(name, value, is_serializable_func)


def _process_ndarray(
    name: str, value: np.ndarray, should_store_inline, to_serializable
) -> Dict[str, Any]:
    """Process numpy array argument."""
    if should_store_inline(value):
        return {
            "name": name,
            "data": to_serializable(value),
            "dtype": str(value.dtype),
        }
    else:
        # Mark for file storage (will be handled by serializer)
        return {
            "name": name,
            "data": "__FILE__",
            "dtype": str(value.dtype),
            "_array": value,  # Temporary, removed during serialization
        }


def _process_array_list(
    name: str, value: list, to_serializable, should_store_inline=None
) -> Dict[str, Any]:
    """Process list of arrays argument.

    For list of arrays (boxplot, violinplot data), we mark them for file
    storage using _array key, same as single arrays.
    """
    # Convert list of arrays to single 2D array if possible (same length arrays)
    # Otherwise concatenate with padding or store as jagged array
    try:
        lengths = [len(arr) for arr in value]
        if len(set(lengths)) == 1:
            # All same length - can stack
            stacked = np.column_stack(value)
        else:
            # Jagged array - pad to max length
            max_len = max(lengths)
            padded = []
            for arr in value:
                if len(arr) < max_len:
                    pad_arr = np.full(max_len, np.nan)
                    pad_arr[: len(arr)] = arr
                    padded.append(pad_arr)
                else:
                    padded.append(arr)
            stacked = np.column_stack(padded)
    except Exception:
        # Fallback to original inline storage
        arrays_data = [to_serializable(arr) for arr in value]
        dtypes = [str(arr.dtype) for arr in value]
        return {
            "name": name,
            "data": arrays_data,
            "dtype": (dtypes[0] if len(set(dtypes)) == 1 else dtypes),
            "_is_array_list": True,
        }

    # Record the ACTUAL stored dtype (stacked's), not the original per-array
    # dtype: a jagged int array is NaN-padded to float64 BEFORE it hits the CSV,
    # so recording the original int64 made load_array crash on the "nan" cells.
    # For equal-length arrays stacked keeps the input dtype, so this is a no-op
    # there. (card figrecipe-csv-roundtrip-writer-reader-asymmetry #4)
    dtype_str = str(stacked.dtype)

    # Mark for file storage (same pattern as single arrays)
    return {
        "name": name,
        "data": "__FILE__",
        "dtype": dtype_str,
        "_array": stacked,  # Will be saved to CSV by serializer
        "_is_array_list": True,
        "_n_arrays": len(value),
        "_array_lengths": lengths,
    }


def _process_scalar(name: str, value: Any, is_serializable_func) -> Dict[str, Any]:
    """Process scalar or other value.

    A value nothing else could handle is stored as its text — but never
    SILENTLY: see :class:`UnrecordableArgumentWarning`, which is the fix for
    card figrecipe-recorder-str-fallback-swallows-unserializable-args-20260906.
    """
    # numpy scalars (np.int64, np.float64, np.bool_, …) are not natively
    # serializable. np.float64 happens to subclass Python float so it slips
    # through, but np.int64 does NOT subclass int -> it falls to the str(value)
    # branch and serializes as e.g. '0'. A string coordinate turns the axis into
    # a category axis and breaks reproduce/compose (ConversionError: Failed to
    # convert value(s) to axis units: '0'). Coerce any numpy scalar to its native
    # Python type so coordinates round-trip as numbers.
    if isinstance(value, np.generic):
        value = value.item()
    try:
        if is_serializable_func(value):
            # The good path: numbers, strings, bools — nothing to announce.
            return {"name": name, "data": value}
        text = str(value)
    except (TypeError, ValueError):
        text = str(value)
    _warn_text_recorded(name, value, text)
    return {"name": name, "data": text}


def _warn_text_recorded(name: str, value: Any, text: str) -> None:
    """Say that an argument is going into the recipe as TEXT.

    Not an error: the text replays deterministically, and for a string-like
    object it may be what the caller meant. But a recipe that passes a string
    where the figure was drawn from an object is not faithful, and only the
    caller can decide what to pass instead — so the warning names the argument,
    its type, and the remedy.
    """
    warnings.warn(
        f"figrecipe is recording argument {name!r} as TEXT: "
        f"{type(value).__name__} is not serializable, so the recipe stores "
        f"{text!r} and a replay will pass that string where this call passed an "
        f"object. The figure is correct; its recipe is not faithful. Pass "
        f"something recordable at the call site (e.g. list(...)/np.asarray(...) "
        f"of the values, or the string you actually mean) to remove this warning.",
        UnrecordableArgumentWarning,
        stacklevel=3,
    )


__all__ = [
    "RE_ITERABLE_SEQUENCES",
    "UnrecordableArgumentError",
    "UnrecordableArgumentWarning",
    "process_args",
]

# EOF
