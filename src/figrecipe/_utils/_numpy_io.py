#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NumPy array I/O utilities for figrecipe."""

import csv
import io
import locale
from pathlib import Path
from typing import Literal, Union

import numpy as np

from .._host._limits import check_letters, check_text_type, check_unpacked
from .._host._project_files import make_folder, open_named, write_beside
from ._grid import grid_id, parse_grid_id

# Threshold for inline vs file storage (in elements)
# Set to 0 for consistent CSV storage (all data in CSV, YAML contains only structure)
INLINE_THRESHOLD = 0

# Data format type
DataFormat = Literal["csv", "npz", "inline"]

# CSV format type: single file with all columns vs separate files per variable
CsvFormat = Literal["single", "separate"]


def should_store_inline(data: np.ndarray) -> bool:
    """Determine if array should be stored inline or as file.

    Parameters
    ----------
    data : np.ndarray
        Array to check.

    Returns
    -------
    bool
        True if array is small enough for inline storage.
    """
    return data.size <= INLINE_THRESHOLD


def save_array(
    data: np.ndarray,
    path: Union[str, Path],
    data_format: DataFormat = "csv",
) -> Path:
    """Save numpy array to file.

    Parameters
    ----------
    data : np.ndarray
        Array to save.
    path : str or Path
        Output file path (extension will be set based on format).
    data_format : str
        Format to use: 'csv' (default), 'npz', or 'inline'.
        Note: 3D+ arrays (e.g., RGBA images) automatically use 'npz'
        since CSV cannot properly represent multi-dimensional data.

    Returns
    -------
    Path
        Path to saved file.
    """
    path = Path(path)
    make_folder(path.parent)

    # 3D+ arrays (like RGBA images) must use NPZ since CSV can't handle them
    if data.ndim > 2 and data_format == "csv":
        data_format = "npz"

    if data_format == "csv":
        path = path.with_suffix(".csv")
        save_array_csv(data, path)
    elif data_format == "npz":
        path = path.with_suffix(".npz")
        buffer = io.BytesIO()
        np.savez_compressed(buffer, data=data)
        write_beside(path, buffer.getvalue())
    else:
        path = path.with_suffix(".npy")
        buffer = io.BytesIO()
        np.save(buffer, data)
        write_beside(path, buffer.getvalue())

    return path


def _v2_rows(data: np.ndarray):
    """Return ``(rows, marker_tokens)`` for the typed v2 CSV format.

    ``rows`` is a list of string cells (mask columns already appended for
    masked arrays). Used only for bool, timedelta64, and MaskedArray -- the
    dtypes the plain ``str()`` writer cannot round-trip (card figrecipe-csv-
    roundtrip-writer-reader-asymmetry). Everything else stays on the plain path.
    """
    masked = isinstance(data, np.ma.MaskedArray)
    arr = data.data if masked else data
    mask = np.ma.getmaskarray(data) if masked else None
    kind = arr.dtype.kind
    td_unit = str(arr.dtype).split("[")[-1].rstrip("]") if kind == "m" else None
    # int64 of a timedelta64 array is its count in the array's OWN unit.
    # (int() on a timedelta64 SCALAR raises; the array astype is the safe path.)
    counts = arr.astype("int64") if kind == "m" else None

    def fmt(r, c):
        if kind == "b":
            v = arr[r] if c is None else arr[r, c]
            return "1" if bool(v) else "0"
        if kind == "m":
            n = counts[r] if c is None else counts[r, c]
            return f"{int(n)}{td_unit}"
        v = arr[r] if c is None else arr[r, c]
        return v

    rows = []
    if arr.ndim == 1:
        for r in range(arr.size):
            row = [fmt(r, None)]
            if masked:
                row.append("1" if mask[r] else "0")
            rows.append(row)
    else:
        C = arr.shape[1]
        for r in range(arr.shape[0]):
            row = [fmt(r, c) for c in range(C)]
            if masked:
                row.extend("1" if mask[r, c] else "0" for c in range(C))
            rows.append(row)

    tokens = ["fmt: 2"]
    if masked:
        tokens.append("mask")
    if td_unit:
        tokens.append("unit=" + td_unit)
    return rows, tokens


def _v2_parse(rows, dtype, masked, td_unit):
    """Parse typed v2 CSV string cells back into an array (data-level round-trip)."""
    if masked:
        C = len(rows[0]) // 2
        data_cells = [row[:C] for row in rows]
        mask_bits = [row[C:] for row in rows]
        arr = _v2_parse(data_cells, dtype, False, td_unit)
        if C == 1:
            mask = np.array([b[0] == "1" for b in mask_bits])
        else:
            mask = np.array([[b == "1" for b in row] for row in mask_bits])
        return np.ma.array(arr, mask=mask)

    is_1d = all(len(row) == 1 for row in rows)
    vals = [row[0] for row in rows] if is_1d else rows
    kind = np.dtype(dtype).kind if dtype is not None else None

    # bool: numpy's bool-from-string treats ANY non-empty string as True, so map
    # "1"/"0" explicitly -- exactly the failure the card describes (all-true).
    if kind == "b":
        if is_1d:
            bits = [1 if v == "1" else 0 for v in vals]
        else:
            bits = [[1 if v == "1" else 0 for v in row] for row in vals]
        return np.array(bits, dtype="bool")
    if kind == "m" and td_unit:
        n = len(td_unit)
        if is_1d:
            counts = [int(v[:-n]) for v in vals]
        else:
            counts = [[int(v[:-n]) for v in row] for row in vals]
        return np.array(counts, dtype="int64").astype(dtype)

    if dtype is None:
        try:
            return np.array(vals, dtype=np.float64)
        except ValueError:
            return np.array(vals, dtype=object)
    return np.array(vals, dtype=dtype)


def save_array_csv(data: np.ndarray, path: Union[str, Path]) -> Path:
    """Save numpy array to CSV file.

    Parameters
    ----------
    data : np.ndarray
        Array to save.
    path : str or Path
        Output CSV file path.

    Returns
    -------
    Path
        Path to saved file.

    Notes
    -----
    Dtype is stored in the YAML recipe file, not in CSV. CSV contains only the
    raw data values for clean import into other tools.

    Round-trip safety (card figrecipe-csv-roundtrip-writer-reader-asymmetry):
    bool, timedelta64, and MaskedArray cannot round-trip through the plain
    ``str()`` writer + ``np.array(..., dtype=...)`` reader -- bool reloads as
    all-true, timedelta64 crashes, and the mask is lost. Those are written in a
    typed v2 format marked by a ``# fmt: 2`` header the reader understands.
    Every other dtype keeps the exact plain (unmarked) output, so existing
    files/recipes are byte-identical to before and the legacy reader path is
    untouched.
    """
    path = Path(path)
    make_folder(path.parent)
    f = io.StringIO(newline="")
    writer = csv.writer(f)

    # Plain path -- byte-identical to the historical writer.
    if not isinstance(data, np.ma.MaskedArray) and data.dtype.kind not in ("b", "m"):
        # Write data only (dtype stored in YAML)
        if data.ndim == 1:
            for val in data:
                writer.writerow([val])
        else:
            for row in data:
                writer.writerow(row if hasattr(row, "__iter__") else [row])
    else:
        # Typed v2 path (bool / timedelta64 / masked).
        rows, tokens = _v2_rows(data)
        f.write("# " + "; ".join(tokens) + "\n")
        for row in rows:
            writer.writerow(row)
    # The encoding ``load_array_csv`` opens the file with.
    encoding = locale.getpreferredencoding(False)
    return write_beside(path, f.getvalue().encode(encoding))


def load_array_csv(path: Union[str, Path], dtype=None) -> np.ndarray:
    """Load numpy array from CSV file.

    Parameters
    ----------
    path : str or Path
        Path to CSV file.
    dtype : dtype, optional
        Expected dtype (from YAML recipe). If None, infers from data.

    Returns
    -------
    np.ndarray (or np.ma.MaskedArray)
        Loaded array.

    Notes
    -----
    Supports the legacy format (with a ``# dtype:`` header, or no header) and
    the typed v2 format (``# fmt: 2``) that ``save_array_csv`` emits for bool,
    timedelta64, and MaskedArray so those round-trip losslessly.
    """
    path = Path(path)
    data_rows = []
    v2 = False
    v2_masked = False
    v2_unit = None

    with open_named(path, "r", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row:
                continue
            first = row[0]
            if first.startswith("# fmt: 2"):
                v2 = True
                for tok in first.split(";")[1:]:
                    tok = tok.strip()
                    if tok == "mask":
                        v2_masked = True
                    elif tok.startswith("unit="):
                        v2_unit = tok[len("unit="):]
                continue
            # Skip legacy dtype header for backwards compatibility
            if first.startswith("# dtype:"):
                if dtype is None:
                    dtype_str = first.replace("# dtype:", "").strip()
                    dtype = np.dtype(dtype_str)
                continue
            data_rows.append(row)

    # Parse data
    if not data_rows:
        return np.array([], dtype=dtype)

    if v2:
        return _v2_parse(data_rows, dtype, v2_masked, v2_unit)

    # Legacy path (unchanged).
    # Check if 1D (single column)
    if all(len(row) == 1 for row in data_rows):
        data = [row[0] for row in data_rows]
    else:
        data = data_rows

    if dtype is not None and np.dtype(dtype).kind in "SU":
        check_text_type(str(dtype), data)
        check_letters([cell for row in data_rows for cell in row])

    # Infer dtype if not provided
    if dtype is None:
        # Try to convert to float, fall back to object for non-numeric data
        try:
            return np.array(data, dtype=np.float64)
        except ValueError:
            # Non-numeric data (e.g., categorical strings)
            return np.array(data, dtype=object)

    return np.array(data, dtype=dtype)


def load_array(path: Union[str, Path], dtype=None) -> np.ndarray:
    """Load numpy array from file.

    Parameters
    ----------
    path : str or Path
        Path to .npy, .npz, or .csv file.
    dtype : dtype, optional
        Expected dtype for the array. If None, infers from data.

    Returns
    -------
    np.ndarray
        Loaded array.
    """
    path = Path(path)

    if path.suffix == ".npz":
        with open_named(path) as stream, np.load(stream) as f:
            check_unpacked(f, path)
            arr = f["data"]
            if dtype is not None:
                check_text_type(str(dtype), arr)
                arr = arr.astype(dtype)
            return arr
    elif path.suffix == ".csv":
        return load_array_csv(path, dtype=dtype)
    else:
        with open_named(path) as stream:
            arr = np.load(stream)
        if dtype is not None:
            check_text_type(str(dtype), arr)
            arr = arr.astype(dtype)
        return arr


def to_serializable(data) -> Union[list, dict]:
    """Convert numpy array to serializable format for inline storage.

    Parameters
    ----------
    data : array-like
        Data to convert.

    Returns
    -------
    list or dict
        Serializable representation.
    """
    if hasattr(data, "tolist"):
        return data.tolist()
    elif hasattr(data, "values"):  # pandas
        return data.values.tolist()
    else:
        return list(data)


def from_serializable(data, dtype=None) -> np.ndarray:
    """Convert serializable format back to numpy array.

    Parameters
    ----------
    data : list
        Serializable data.
    dtype : dtype, optional
        Target dtype.

    Returns
    -------
    np.ndarray
        Numpy array.
    """
    return np.array(data, dtype=dtype)


def _sanitize_trace_id(trace_id: str) -> str:
    """Sanitize trace ID for use in CSV column names.

    Parameters
    ----------
    trace_id : str
        Raw trace identifier.

    Returns
    -------
    str
        Sanitized trace ID safe for CSV column names.
    """
    if not trace_id:
        return "unnamed"

    sanitized = str(trace_id).lower()
    result = []
    for char in sanitized:
        if char.isalnum():
            result.append(char)
        elif char in (" ", "_", "(", ")", "[", "]", "{", "}", "/", "\\", ".", "-"):
            result.append("-")

    sanitized = "".join(result)
    while "--" in sanitized:
        sanitized = sanitized.replace("--", "-")
    return sanitized.strip("-") or "unnamed"


def _get_csv_column_name(
    variable: str,
    ax_row: int = 0,
    ax_col: int = 0,
    trace_id: str = None,
) -> str:
    """Get CSV column name in scitex-compatible short format.

    Format: r{row}c{col}_{trace_id}_{variable}

    This shorter format is optimized for:
    - Excel/SigmaPlot column header display
    - Programmatic parsing with regex: r(\\d+)c(\\d+)_(.+)_([a-z]+)
    - Maintaining all necessary information

    Parameters
    ----------
    variable : str
        Variable name (e.g., "x", "y").
    ax_row : int
        Row position of axes in grid.
    ax_col : int
        Column position of axes in grid.
    trace_id : str, optional
        Trace identifier.

    Returns
    -------
    str
        Full column name (e.g., "r0c0_sine_wave_x").
    """
    safe_id = _sanitize_trace_id(trace_id) if trace_id else "0"
    return f"{grid_id(ax_row, ax_col)}_{safe_id}_{variable.lower()}"


def save_arrays_single_csv(
    arrays_by_trace: dict,
    path: Union[str, Path],
) -> Path:
    """Save all arrays to single wide CSV file (scitex/SigmaPlot-compatible).

    Parameters
    ----------
    arrays_by_trace : dict
        Nested dict: {ax_key: {trace_id: {"x": arr, "y": arr, ...}, ...}, ...}
        Where ax_key is like "ax_0_0" (row_col format).
    path : str or Path
        Output CSV file path.

    Returns
    -------
    Path
        Path to saved file.

    Raises
    ------
    ImportError
        If pandas is not installed (required for single CSV format).
    """
    try:
        import pandas as pd
    except ImportError as e:
        raise ImportError(
            "pandas is required for csv_format='single'. "
            "Install with: pip install pandas"
        ) from e

    path = Path(path)
    make_folder(path.parent)

    # Collect all columns
    columns = {}
    max_len = 0

    for ax_key, traces in arrays_by_trace.items():
        # Parse ax_key (accepts "r0c0" or legacy "ax_0_0") to get row, col
        parsed = parse_grid_id(ax_key)
        ax_row, ax_col = parsed if parsed else (0, 0)

        for trace_id, variables in traces.items():
            for var_name, arr in variables.items():
                if arr is None:
                    continue
                arr = np.asarray(arr).flatten()
                col_name = _get_csv_column_name(var_name, ax_row, ax_col, trace_id)
                columns[col_name] = arr
                max_len = max(max_len, len(arr))

    if not columns:
        # No data to save
        return path

    # Pad shorter arrays with NaN
    for col_name, arr in columns.items():
        if len(arr) < max_len:
            padded = np.full(max_len, np.nan)
            padded[: len(arr)] = arr
            columns[col_name] = padded

    # Create DataFrame and save
    df = pd.DataFrame(columns)
    write_beside(path, df.to_csv(index=False).encode("utf-8"))

    return path


def load_single_csv(path: Union[str, Path]) -> dict:
    """Load arrays from single wide CSV file.

    Supports both formats:
    - Short format: r{row}c{col}_{trace_id}_{variable}
    - Legacy format: ax-row-{row}-col-{col}_trace-id-{id}_variable-{var}

    Parameters
    ----------
    path : str or Path
        Path to CSV file.

    Returns
    -------
    dict
        Nested dict: {ax_key: {trace_id: {"x": arr, "y": arr, ...}, ...}, ...}

    Raises
    ------
    ImportError
        If pandas is not installed (required for single CSV format).
    """
    import re

    try:
        import pandas as pd
    except ImportError as e:
        raise ImportError(
            "pandas is required for loading single CSV format. "
            "Install with: pip install pandas"
        ) from e

    path = Path(path)
    with open_named(path) as stream:
        df = pd.read_csv(stream)

    result = {}

    # Regex patterns for both formats
    short_pattern = re.compile(r"^r(\d+)c(\d+)_(.+)_([a-z]+)$")
    legacy_pattern = re.compile(r"^ax-row-(\d+)-col-(\d+)_trace-id-(.+)_variable-(.+)$")

    for col_name in df.columns:
        ax_row = ax_col = None
        trace_id = variable = None

        # Try short format first
        match = short_pattern.match(col_name)
        if match:
            ax_row, ax_col = int(match.group(1)), int(match.group(2))
            trace_id = match.group(3)
            variable = match.group(4)
        else:
            # Try legacy format
            match = legacy_pattern.match(col_name)
            if match:
                ax_row, ax_col = int(match.group(1)), int(match.group(2))
                trace_id = match.group(3)
                variable = match.group(4)

        if ax_row is None:
            continue

        ax_key = grid_id(ax_row, ax_col)

        if ax_key not in result:
            result[ax_key] = {}
        if trace_id not in result[ax_key]:
            result[ax_key][trace_id] = {}

        # Get array, dropping NaN values
        arr = df[col_name].dropna().values
        result[ax_key][trace_id][variable] = arr

    return result
