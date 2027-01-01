#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Data resolution utilities for declarative plot creation."""

import io
from itertools import chain
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from .._host._hosting import is_hosted
from .._host._limits import check_unpacked
from .._host._project_files import locate, open_named
from .._serializer._clew import collect_input

# Resolved CSV paths map to a file version and the parsed data.
_csv_cache: Dict[str, tuple[tuple[int, ...], Any]] = {}


def resolve_data(
    data: Any,
    data_file: Optional[str] = None,
    *,
    data_directory: Optional[Path] = None,
    require_file: bool = False,
) -> Any:
    """Resolve data - could be inline list, column name (with data_file), or file path.

    Parameters
    ----------
    data : Any
        Data specification. Can be:
        - List/tuple: converted to numpy array
        - String: if data_file is provided, treated as column name
                  otherwise, treated as file path (.npy, .csv, single-array .npz)
        - Other: returned as-is
    data_file : str, optional
        Path to CSV file. If provided, string `data` is treated as column name.
    data_directory : Path, optional
        Local fallback directory for relative data files.
    require_file : bool, optional
        Raise if a recognized filename is absent and cannot be a literal.

    Returns
    -------
    Any
        Resolved data (typically numpy array).

    Examples
    --------
    # Direct data
    >>> resolve_data([1, 2, 3])
    array([1, 2, 3])

    # CSV column
    >>> resolve_data("temperature", data_file="experiment.csv")
    array([20.5, 21.0, ...])  # from temperature column
    """
    if data is None:
        return None

    if isinstance(data, (list, tuple)):
        # Handle inhomogeneous arrays (e.g., boxplot data with different group sizes)
        try:
            return np.array(data)
        except ValueError:
            # Fallback for inhomogeneous shapes - return as list for boxplot/violin
            return list(data)

    if isinstance(data, str):
        # If data_file provided, treat string as column name
        if data_file is not None:
            name = Path(data_file)
            if data_directory is not None and not is_hosted():
                if not name.is_absolute() and not name.exists():
                    beside_spec = data_directory / name
                    if beside_spec.is_file():
                        name = beside_spec
            return _load_csv_column(str(name), data)

        # Otherwise, treat as file path
        if Path(data).suffix in (".npy", ".csv", ".npz"):
            name = Path(data)
            if data_directory is not None and not is_hosted():
                if not name.is_absolute() and not name.is_file():
                    name = data_directory / name
            path = locate(name)
            if not require_file and not path.exists():
                return data
            try:
                stream = open_named(name)
            except FileNotFoundError as exc:
                if exc.filename is None:
                    raise
                raise FileNotFoundError(
                    exc.errno, "Plot data file was not found", str(path.absolute())
                ) from exc
            with stream:
                collect_input(path)
                if data.endswith(".csv"):
                    return np.loadtxt(stream, delimiter=",")
                loaded = np.load(io.BytesIO(stream.read()))
                if not isinstance(loaded, np.lib.npyio.NpzFile):
                    return loaded
                with loaded:
                    check_unpacked(loaded, data)
                    if len(loaded.files) != 1:
                        raise ValueError(
                            f"Plot data file {data!r} contains {len(loaded.files)} "
                            "arrays. Save exactly one array per NPZ file."
                        )
                    array = loaded[loaded.files[0]]
                    if not isinstance(array, np.ndarray):
                        raise ValueError(
                            f"Plot data file {data!r} contains a member that is "
                            "not a NumPy array."
                        )
                    return array

    return data


def _read_csv(csv_path: str) -> Any:
    """The whole table: a DataFrame, or header and numbers without pandas."""
    try:
        import pandas as pd
    except ImportError:
        return _read_csv_with_numpy(csv_path)
    with open_named(csv_path) as f:
        return pd.read_csv(f)


def _read_csv_with_numpy(csv_path: str) -> dict:
    """Read CSV headers and numeric data without pandas."""
    with open_named(csv_path, "r") as f:
        header = f.readline().strip().split(",")
        # Match NumPy's default comment handling when looking for the first row.
        first_row = next((line for line in f if line.partition("#")[0].strip()), None)
        if first_row is None:
            data = np.empty((0, len(header)))
        else:
            data = np.genfromtxt(chain((first_row,), f), delimiter=",", ndmin=2)
        return {"header": header, "data": data}


def _load_csv_column(csv_path: str, column_name: str) -> np.ndarray:
    """Load a specific column from a CSV file.

    Uses pandas if available (handles headers better), falls back to numpy.
    """
    collect_input(locate(csv_path))
    if is_hosted():
        # Every reading is checked anew; nothing is kept between requests.
        cached = _read_csv(csv_path)
    else:
        path = Path(csv_path).resolve()
        key = str(path)
        stat = path.stat()
        version = (
            stat.st_dev,
            stat.st_ino,
            stat.st_size,
            stat.st_mtime_ns,
            stat.st_ctime_ns,
        )
        entry = _csv_cache.get(key)
        if entry is None or entry[0] != version:
            entry = (version, _read_csv(key))
            _csv_cache[key] = entry
        cached = entry[1]

    # Extract column
    try:
        import pandas as pd

        if isinstance(cached, pd.DataFrame):
            if column_name not in cached.columns:
                raise ValueError(
                    f"Column '{column_name}' not found. "
                    f"Available: {list(cached.columns)}"
                )
            return cached[column_name].values
    except ImportError:
        pass

    # Numpy fallback
    if isinstance(cached, dict):
        header = cached["header"]
        data = cached["data"]
        if column_name not in header:
            raise ValueError(f"Column '{column_name}' not found. Available: {header}")
        col_idx = header.index(column_name)
        return data[:, col_idx]

    raise ValueError(f"Cannot extract column from cached data type: {type(cached)}")


def clear_csv_cache() -> None:
    """Clear the CSV file cache."""
    global _csv_cache
    _csv_cache.clear()


# EOF
