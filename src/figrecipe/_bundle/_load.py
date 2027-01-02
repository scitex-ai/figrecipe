#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Load and reproduce from bundle (ZIP format)."""

import json
import warnings
from io import StringIO
from math import prod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import pandas as pd

from .._host._hosting import HostRefusal
from .._host._project_files import named_path, open_named, recipe_files
from .._host._tex import check_offered
from .._host._zip import read_zip
from .._reproducer._warnings import ReplayFailureWarning
from ._extract import INTEGER_CSV_DTYPES
from ._paths import DATA_FILENAME, SPEC_FILENAME, STYLE_FILENAME, is_spec_member


def load_bundle(
    path: Union[str, Path],
) -> Tuple[Dict[str, Any], Dict[str, Any], Optional[pd.DataFrame]]:
    """Load bundle components from ZIP file.

    Parameters
    ----------
    path : str or Path
        Path to bundle ZIP file.

    Returns
    -------
    tuple
        (spec, style, data) where data is DataFrame or None.
    """
    with recipe_files(path) as scoped_path:
        path = named_path(scoped_path)
        if not path.exists():
            raise FileNotFoundError(f"Bundle not found: {path}")

        # Handle both ZIP and directory formats
        loaded = _load_from_directory(path) if path.is_dir() else _load_from_zip(path)
    check_offered(loaded[0], loaded[1])
    return loaded


def _load_from_zip(path: Path) -> Tuple[Dict, Dict, Optional[pd.DataFrame]]:
    """Load bundle from ZIP file.

    Supports both formats:
    - New format: files inside root directory (e.g., figure/spec.json)
    - Legacy format: files at root (e.g., spec.json)
    """
    with read_zip(path) as zf:
        # Determine prefix (new format uses zip stem as root directory)
        namelist = zf.namelist()
        root_dir = path.stem

        # Check if files are in root directory (new format) or at root (legacy)
        if f"{root_dir}/{SPEC_FILENAME}" in namelist:
            prefix = f"{root_dir}/"
        elif SPEC_FILENAME in namelist:
            prefix = ""
        else:
            # Try to find spec.json in any subdirectory
            spec_files = [name for name in namelist if is_spec_member(name)]
            if spec_files:
                prefix = spec_files[0].removesuffix(SPEC_FILENAME)
            else:
                raise FileNotFoundError(f"spec.json not found in bundle: {path}")

        # Load spec
        try:
            with zf.open(f"{prefix}{SPEC_FILENAME}") as f:
                spec = json.load(f)
        except KeyError:
            raise FileNotFoundError(f"spec.json not found in bundle: {path}")

        # Load style
        style = {}
        try:
            with zf.open(f"{prefix}{STYLE_FILENAME}") as f:
                style = json.load(f)
        except KeyError:
            pass  # style.json is optional

        # Load data
        data = None
        try:
            with zf.open(f"{prefix}{DATA_FILENAME}") as f:
                data = _read_bundle_data(StringIO(f.read().decode("utf-8")), spec)
        except KeyError:
            pass  # data.csv is optional

    return spec, style, data


def _load_from_directory(path: Path) -> Tuple[Dict, Dict, Optional[pd.DataFrame]]:
    """Load bundle from directory (legacy support)."""
    spec_path = path / SPEC_FILENAME
    if not spec_path.exists():
        raise FileNotFoundError(f"spec.json not found in bundle: {path}")

    with open_named(spec_path, "r") as f:
        spec = json.load(f)

    style = {}
    style_path = path / STYLE_FILENAME
    if style_path.exists():
        with open_named(style_path, "r") as f:
            style = json.load(f)

    data = None
    data_path = path / DATA_FILENAME
    if data_path.exists():
        with open_named(data_path) as f:
            data = _read_bundle_data(f, spec)

    return spec, style, data


def _read_bundle_data(file, spec):
    # Restrict dtype declarations to the nullable integer types emitted by the writer.
    declared = spec.get("data_dtypes")
    dtypes = (
        {
            column: dtype
            for column, dtype in declared.items()
            if isinstance(dtype, str) and dtype in INTEGER_CSV_DTYPES
        }
        if isinstance(declared, dict)
        else {}
    )
    return pd.read_csv(file, dtype=dtypes)


def reproduce_bundle(
    path: Union[str, Path],
    apply_style: bool = True,
):
    """Redraw a figure from the ``spec.json`` and ``style.json`` of a bundle.

    Shows edits to these files. The axes size in mm is not kept and the traces of
    several axes are drawn into one. For editable reconstruction, use
    ``fr.reproduce(path)`` with a bundle containing ``recipe.yaml`` or with
    the original YAML recipe and its data. The bundled export shows the
    original rendering when available.

    Parameters
    ----------
    path : str or Path
        Path to bundle (ZIP file or directory).
    apply_style : bool
        Whether to apply saved style (default: True).

    Returns
    -------
    tuple
        (fig, axes) reproduced from bundle.
    """
    spec, style, data = load_bundle(path)
    recipe_only = spec.get("recipe_only")
    if isinstance(recipe_only, list):
        omitted = [
            feature
            for feature in ("colorbars", "insets", "panel labels")
            if feature in recipe_only
        ]
        if omitted:
            warnings.warn(
                f"figrecipe: spec-based bundle replay omits {', '.join(omitted)}. "
                "See the bundled export for the original rendering.",
                ReplayFailureWarning,
                stacklevel=2,
            )

    # Create figure
    from .. import subplots

    fig_spec = spec.get("figure", {})
    mm_layout = fig_spec.get("mm_layout")

    if mm_layout:
        # Use mm-based layout
        fig, axes = subplots(
            nrows=mm_layout.get("nrows", 1),
            ncols=mm_layout.get("ncols", 1),
            axes_width_mm=mm_layout.get("axes_width_mm"),
            axes_height_mm=mm_layout.get("axes_height_mm"),
            margin_left_mm=mm_layout.get("margin_left_mm"),
            margin_right_mm=mm_layout.get("margin_right_mm"),
            margin_bottom_mm=mm_layout.get("margin_bottom_mm"),
            margin_top_mm=mm_layout.get("margin_top_mm"),
            space_w_mm=mm_layout.get("space_w_mm"),
            space_h_mm=mm_layout.get("space_h_mm"),
        )
    else:
        # Use figsize
        figsize = None
        if fig_spec.get("width_inches") and fig_spec.get("height_inches"):
            figsize = (fig_spec["width_inches"], fig_spec["height_inches"])

        fig, axes = subplots(figsize=figsize)

    # Ensure axes is iterable
    if not hasattr(axes, "__iter__"):
        axes = [axes]

    if len(spec.get("axes", {})) > 1:
        warnings.warn(
            f"figrecipe: spec-based bundle replay draws the {len(spec['axes'])} "
            "axes into one. View the original layout in the export under exports/, "
            "if present. For editable replay, use fr.reproduce() with a bundle "
            "containing recipe.yaml or the original YAML recipe with its data beside it.",
            ReplayFailureWarning,
            stacklevel=2,
        )

    # Replay traces
    _replay_traces(spec, style, data, axes, apply_style)

    return fig, axes


def _replay_traces(spec, style, data, axes, apply_style):
    """Replay traces from spec onto axes."""
    for ax_key, ax_spec in spec.get("axes", {}).items():
        # Find matching axes (simple mapping for now)
        ax = axes[0] if len(axes) == 1 else axes.flat[0]

        for trace in ax_spec.get("traces", []):
            func_name = trace["function"]
            func = None if func_name.startswith("_") else getattr(ax, func_name, None)

            if func is None:
                warnings.warn(f"Unknown function: {func_name}", ReplayFailureWarning)
                continue

            # Get kwargs
            kwargs = trace.get("kwargs", {})

            # Apply style overrides
            if apply_style:
                trace_style = (
                    style.get("axes", {})
                    .get(ax_key, {})
                    .get("traces", {})
                    .get(trace["id"], {})
                )
                kwargs.update(trace_style)

            # Add ID
            kwargs["id"] = trace["id"]

            try:
                args = []
                data_shapes = trace.get("data_shapes", {})
                for arg_name, col_name in trace.get("data_columns", {}).items():
                    if data is None or col_name not in data:
                        raise ValueError(f"Missing data column {col_name!r}")
                    column = data[col_name]
                    if arg_name in data_shapes:
                        shape = data_shapes[arg_name]
                        dtype = getattr(column.dtype, "numpy_dtype", None)
                        values = column.iloc[: prod(shape)].to_numpy(dtype=dtype)
                        args.append(values.reshape(shape))
                    else:
                        args.append(column.dropna().to_numpy())
                func(*args, **kwargs)
            except HostRefusal:
                raise
            except Exception as e:
                warnings.warn(
                    f"Failed to replay {func_name}: {e}", ReplayFailureWarning
                )

        # Replay decorations
        for dec in ax_spec.get("decorations", []):
            func_name = dec["function"]
            func = None if func_name.startswith("_") else getattr(ax, func_name, None)

            if func is None:
                warnings.warn(f"Unknown decoration: {func_name}", ReplayFailureWarning)
                continue

            args = []
            for arg in dec.get("args", []):
                if "value" in arg:
                    args.append(arg["value"])

            kwargs = dec.get("kwargs", {})
            kwargs["id"] = dec["id"]

            try:
                func(*args, **kwargs)
            except HostRefusal:
                raise
            except Exception as e:
                warnings.warn(
                    f"Failed to replay {func_name}: {e}", ReplayFailureWarning
                )
