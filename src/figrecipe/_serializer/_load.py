#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Load-side serialization for recipe files (YAML + data files)."""

import copy
import hashlib
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

from .._host._limits import (
    MAX_RECIPE_BYTES,
    check_bytes,
    check_text_type,
    check_values,
)
from .._host._project_files import locate, open_named, recipe_files
from .._host._tex import check_offered
from .._recorder import FigureRecord
from .._utils._numpy_io import (
    load_array,
    load_single_csv,
)
from ._clew import record_input
from ._diagram_icons import bind_diagram_icons
from ._utils import iter_csv_calls


def _convert_diagram_to_figure_recipe(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert standalone diagram YAML to figure recipe format.

    Standalone diagram recipes have ``type: diagram`` with the diagram
    specification under the ``diagram`` key.  This wraps them into the
    standard figure recipe structure so that the editor, composer, and
    reproducer can handle them uniformly.

    Parameters
    ----------
    data : dict
        Raw YAML data with ``type: diagram``.

    Returns
    -------
    dict
        Figure recipe data with embedded diagram call.
    """
    diagram_data = dict(data.get("diagram", {}))
    dpi = data.get("dpi", 200)

    # Compute figsize from diagram dimensions (mm -> inches)
    width_mm = diagram_data.get("width_mm", 200.0)
    height_mm = diagram_data.get("height_mm", 120.0)
    if "xlim" in diagram_data:
        xlim = diagram_data["xlim"]
        width_mm = (xlim[1] if isinstance(xlim, list) else xlim) - (
            xlim[0] if isinstance(xlim, list) else 0
        )
    if "ylim" in diagram_data:
        ylim = diagram_data["ylim"]
        height_mm = (ylim[1] if isinstance(ylim, list) else ylim) - (
            ylim[0] if isinstance(ylim, list) else 0
        )
    figsize = [width_mm / 25.4, height_mm / 25.4]
    diagram_kwargs = {"diagram_data": diagram_data}
    if data.get("font_config") is not None:
        diagram_kwargs["font_config"] = data["font_config"]

    return {
        "figrecipe": data.get("figrecipe", "1.0"),
        "id": data.get("id", "fig_diagram"),
        "created": data.get("created", ""),
        "matplotlib_version": "",
        "figure": {
            "figsize": figsize,
            "dpi": dpi,
            "rcparams": data.get("rcparams"),
        },
        "axes": {
            "ax_0_0": {
                "calls": [
                    {
                        "id": "diagram_0",
                        "function": "diagram",
                        "args": [],
                        "kwargs": diagram_kwargs,
                        "timestamp": data.get("created", ""),
                    }
                ],
                "decorations": [],
            }
        },
    }


# Parsed-recipe cache, keyed by the SHA-256 of the recipe TEXT (never by path or
# mtime, so an edited file can never be served stale). One compose call reads
# each source recipe several times (aspect, content width, placement, replay),
# and ruamel's round-trip parser dominates that cost; a deep copy of a parsed
# document is several times cheaper than parsing it again. Callers always get
# their own deep copy, because ``_resolve_data_references`` and
# ``FigureRecord.from_dict`` mutate what they are given.
_PARSE_CACHE: "OrderedDict[str, Any]" = OrderedDict()
_PARSE_CACHE_MAX = 32
_PARSE_STATS = {"hits": 0, "misses": 0}


def parse_recipe_text(text: str) -> Any:
    """Parse recipe YAML ``text``; identical text is parsed once per process.

    Returns a fresh deep copy on every call, so mutating the result never
    affects later calls.
    """
    key = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
    cached = _PARSE_CACHE.get(key)
    if cached is None:
        _PARSE_STATS["misses"] += 1
        cached = YAML().load(text)
        _PARSE_CACHE[key] = cached
        if len(_PARSE_CACHE) > _PARSE_CACHE_MAX:
            _PARSE_CACHE.popitem(last=False)
    else:
        _PARSE_STATS["hits"] += 1
        _PARSE_CACHE.move_to_end(key)
    return _copy_tree(cached, {})


_IMMUTABLE_SCALARS = (str, int, float, bool, bytes, type(None))


def _copy_tree(node: Any, memo: Dict[int, Any]) -> Any:
    """Deep-copy a parsed YAML tree, keeping its container types.

    About ten times faster than ``copy.deepcopy`` on a ruamel tree, which also
    copies every node's comment and line/column bookkeeping (nothing in
    figrecipe reads it after loading). Nodes shared through YAML anchors stay
    shared, as with a fresh parse; any other type falls back to deepcopy.
    """
    if isinstance(node, _IMMUTABLE_SCALARS):
        return node  # str/int/float subclasses (ruamel scalars) are immutable
    found = memo.get(id(node))
    if found is not None:
        return found
    if type(node) in (CommentedMap, dict):
        out = type(node)()
        memo[id(node)] = out
        for k, v in node.items():
            out[k] = _copy_tree(v, memo)
        return out
    if type(node) in (CommentedSeq, list):
        out = type(node)()
        memo[id(node)] = out
        out.extend(_copy_tree(v, memo) for v in node)
        return out
    return copy.deepcopy(node, memo)


def recipe_parse_cache_info() -> Dict[str, int]:
    """Return ``{"hits", "misses", "size", "maxsize"}`` of the parse cache."""
    return {**_PARSE_STATS, "size": len(_PARSE_CACHE), "maxsize": _PARSE_CACHE_MAX}


def clear_recipe_parse_cache() -> None:
    """Drop every cached parse and reset the counters."""
    _PARSE_CACHE.clear()
    _PARSE_STATS.update(hits=0, misses=0)


def load_recipe(
    path: Union[str, Path], *, temporary_data_dir: Optional[Path] = None
) -> FigureRecord:
    """Load a figure record from YAML file.

    Handles both standard figure recipes and standalone diagram recipes
    (``type: diagram``).  Diagram recipes are converted to figure recipe
    format transparently so the editor, composer, and reproducer all
    work without special-casing.

    Parameters
    ----------
    path : str or Path
        Path to .yaml recipe file.
    temporary_data_dir : Path, optional
        Backing files under this directory must be re-saved from memory.

    Returns
    -------
    FigureRecord
        Loaded figure record.
    """
    record, _ = load_recipe_with_version(path, temporary_data_dir=temporary_data_dir)
    return record


def load_recipe_with_version(
    path: Union[str, Path], *, temporary_data_dir: Optional[Path] = None
) -> Tuple[FigureRecord, Optional[str]]:
    """Load a figure record and the schema version declared by its source."""
    path = Path(path)

    # Record the recipe as a clew input of the active session (no-op without
    # clew). When compose loads its source panel recipes, clew auto-links the
    # panel sessions that produced them -> the provenance chain stays connected
    # through composition.
    record_input(path)

    with recipe_files(path):
        return _load_recipe(path, temporary_data_dir)


def _load_recipe(
    path: Path, temporary_data_dir: Optional[Path] = None
) -> Tuple[FigureRecord, Optional[str]]:
    with open_named(path, "r") as f:
        text = f.read()
    check_bytes(len(text), path, MAX_RECIPE_BYTES)
    data = parse_recipe_text(text)

    if not isinstance(data, dict):
        raise ValueError("Expected a FigRecipe YAML recipe as a mapping.")

    check_offered(data)
    version = data.get("figrecipe")

    # Convert standalone diagram recipes to figure recipe format
    if data.get("type") == "diagram":
        if not isinstance(data.get("diagram"), dict):
            raise ValueError(
                "Expected a FigRecipe YAML recipe with a 'diagram' mapping."
            )
        data = _convert_diagram_to_figure_recipe(data)
    else:
        axes = data.get("axes")
        if "plots" in data or isinstance(axes, list):
            raise ValueError(
                "This is a plot specification. Use 'figrecipe plot' to render it "
                "or pass a YAML recipe saved by FigRecipe."
            )
        if not isinstance(axes, dict) or not all(
            isinstance(axis, dict) for axis in axes.values()
        ):
            raise ValueError("Expected a FigRecipe YAML recipe with an 'axes' mapping.")

    # Resolve data file references
    base_dirs = _data_base_dirs(path)
    bind_diagram_icons(data, lambda ref: _find_data_file(base_dirs, ref))
    data = _resolve_data_references(data, base_dirs, temporary_data_dir)

    return FigureRecord.from_dict(data), str(version) if version is not None else None


def _data_base_dirs(path: Path):
    """Folders a recipe's relative data references are looked up in.

    When a recipe is opened through a symlink (a stable ``figures/x.yaml``
    linking into a run's output folder), ``save`` wrote its data folder beside
    the real file, so the real file's folder comes first and the link's folder
    second. For a plain file both are the same folder.
    """
    try:
        real = path.resolve().parent
    except OSError:
        return [path.parent]
    if real == path.parent.resolve():
        return [path.parent]
    return [real, path.parent]


def _find_data_file(base_dirs, data_ref: str) -> Path:
    """First existing ``base / data_ref``; else the first candidate (for errors)."""
    first = None
    for base in base_dirs:
        candidate = locate(Path(base) / data_ref)
        if candidate.exists():
            return candidate
        first = first or candidate
    return first


def _count(values: Any) -> int:
    """How many single values a (nested) list holds."""
    if isinstance(values, list):
        return sum(map(_count, values))
    return 1


def _drop_memory_keys(arg: Dict[str, Any]) -> int:
    """Remove the keys that only a live record carries; the values that remain.

    ``_array`` stays: ``data_format="inline"`` keeps the data of an argument
    there, as a list. Returns how many values that are.
    """
    for key in ("_source_file", "_loaded_array"):
        arg.pop(key, None)
    if not isinstance(arg.get("_array"), list):
        arg.pop("_array", None)
        return 0
    return _count(arg["_array"])


def _resolve_data_references(
    data: Dict[str, Any],
    base_dir,
    temporary_data_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Resolve file references to actual array data.

    Parameters
    ----------
    data : dict
        Data dictionary with file references.
    base_dir : Path or list of Path
        Base directory (or directories, tried in order) for resolving
        relative paths.

    Returns
    -------
    dict
        Data with arrays loaded.
    """
    base_dirs = (
        [Path(base_dir)] if isinstance(base_dir, (str, Path)) else list(base_dir)
    )
    # Check if this recipe uses single CSV format
    data_info = data.get("data", {})
    if isinstance(data_info, dict) and data_info.get("csv_format") == "single":
        csv_path = _find_data_file(base_dirs, data_info.get("csv_path", ""))
        found = {**data_info, "csv_path": csv_path.name}
        return _resolve_single_csv_references(data, csv_path.parent, found)

    # Original behavior: resolve individual file references. Recurses into
    # ``subpanels`` (``ax.embed()`` / ``ax.inset_axes()`` managed sub-panels):
    # the save side now files large embedded arrays to CSV/NPZ too (see
    # ``_serializer/_save.py::_process_arrays_for_save``), so the loader must
    # resolve those same references back into real array data -- otherwise a
    # sub-panel's arg would carry the raw filename STRING as its "data" value,
    # and replay would try to plot a filename.
    loaded = 0

    def _resolve_call_list(call_list) -> None:
        nonlocal loaded
        for call in call_list:
            for arg in call.get("args", []):
                loaded += _drop_memory_keys(arg)
                check_values(loaded)
                data_ref = arg.get("data")

                # Check if it's a file reference
                if isinstance(data_ref, str) and (
                    data_ref.endswith(".npy")
                    or data_ref.endswith(".npz")
                    or data_ref.endswith(".csv")
                ):
                    file_path = _find_data_file(base_dirs, data_ref)
                    if file_path.exists():
                        # Get dtype from YAML to ensure proper type conversion
                        dtype = arg.get("dtype")
                        arr = load_array(file_path, dtype=dtype)
                        loaded += arr.size
                        check_values(loaded)

                        # Check if this was a list of arrays
                        if arg.get("_is_array_list"):
                            # Reconstruct list of arrays from 2D array
                            n_arrays = arg.get(
                                "_n_arrays", arr.shape[1] if arr.ndim > 1 else 1
                            )
                            there = arr.shape[1] if arr.ndim > 1 else 1
                            if n_arrays > there:
                                raise ValueError(
                                    f"The recipe says that '{data_ref}' holds "
                                    f"{n_arrays} arrays, but it holds {there}."
                                )
                            array_lengths = arg.get("_array_lengths")

                            arrays = []
                            for i in range(n_arrays):
                                if arr.ndim > 1:
                                    col = arr[:, i]
                                else:
                                    col = arr

                                # Trim to original length (remove NaN padding).
                                # Do NOT also filter NaN: the length trim above
                                # already removes the padding, and a second
                                # isnan filter would delete the user's GENUINE
                                # NaNs (e.g. a ragged float array whose real
                                # data contains NaN) -- a silent data change
                                # that the pixel MSE gate cannot see.
                                # (card figrecipe-csv-roundtrip-writer-reader-asymmetry #5)
                                if array_lengths and i < len(array_lengths):
                                    col = col[: array_lengths[i]]
                                arrays.append(col)

                            arg["data"] = [a.tolist() for a in arrays]
                            arg["_loaded_array"] = arrays
                        elif np.issubdtype(arr.dtype, np.datetime64):
                            # datetime64.tolist() yields raw nanosecond ints,
                            # which on re-save would be written INLINE and then
                            # reload as plain numbers (plotting at ~1.3e18
                            # instead of as dates) -- a non-idempotent
                            # save->reproduce->save round-trip. Keep the array
                            # under _array so re-save re-files it as a CSV (ISO
                            # strings, dtype preserved), exactly like the first
                            # save. _loaded_array drives the in-memory replay.
                            arg["_array"] = arr
                            arg["_loaded_array"] = arr
                        else:
                            arg["data"] = arr.tolist()
                            arg["_loaded_array"] = arr

                        source_file = file_path.resolve()
                        if (
                            temporary_data_dir is not None
                            and source_file.is_relative_to(temporary_data_dir)
                        ):
                            # The extraction is removed once replay returns.
                            # Keep the packed array so ragged columns can also
                            # be filed with their existing length metadata.
                            arg["_array"] = arr
                        else:
                            arg["_source_file"] = str(source_file)
                        record_input(file_path)  # clew: data file as input
                    else:
                        # Fail loud: a referenced data file that does not
                        # exist (e.g. a broken/stale compose symlink) must
                        # NOT silently fall through and leave the path string
                        # as the arg -- that surfaces later as a cryptic
                        # "not a valid format string" deep in matplotlib.
                        raise FileNotFoundError(
                            f"Data file missing: {file_path} (the recipe "
                            f"references '{data_ref}'). Restore it, or re-run "
                            f"the script that made this figure."
                        )

    def _resolve_ax_data(ax_data) -> None:
        _resolve_call_list(ax_data.get("calls", []))
        _resolve_call_list(ax_data.get("decorations", []))
        for sp in ax_data.get("subpanels", []) or []:
            sp_axes = sp.get("axes")
            if sp_axes is not None:
                _resolve_ax_data(sp_axes)

    for ax_key, ax_data in data.get("axes", {}).items():
        _resolve_ax_data(ax_data)

    return data


def _resolve_single_csv_references(
    data: Dict[str, Any],
    base_dir: Path,
    data_info: Dict[str, Any],
) -> Dict[str, Any]:
    """Resolve references from single CSV format.

    Parameters
    ----------
    data : dict
        Data dictionary with file references.
    base_dir : Path
        Base directory for resolving relative paths.
    data_info : dict
        Data section from recipe with csv_path and csv_format.

    Returns
    -------
    dict
        Data with arrays loaded from single CSV.
    """
    csv_path = base_dir / data_info.get("csv_path", "")
    if not csv_path.exists():
        return data

    # Load all arrays from single CSV
    arrays_by_trace = load_single_csv(csv_path)
    record_input(csv_path)
    unique_trace_ids = data_info.get("unique_trace_ids", False)

    # Map loaded arrays back to args
    inline = 0
    for ax_key, ax_data in data.get("axes", {}).items():
        trace_data = arrays_by_trace.get(ax_key, {})

        for call, trace_id, legacy_id in iter_csv_calls(ax_data):
            trace_arrays = trace_data.get(
                trace_id if unique_trace_ids else legacy_id, {}
            )

            for arg in call.get("args", []):
                inline += _drop_memory_keys(arg)
                check_values(inline)
                var_name = arg.get("name", "").lower()

                if var_name in trace_arrays:
                    arr = trace_arrays[var_name]
                    dtype = arg.get("dtype")
                    if dtype is not None:
                        check_text_type(str(dtype), arr)
                        arr = arr.astype(dtype)
                    arg["data"] = arr.tolist()
                    arg["_loaded_array"] = arr

    return data


__all__ = ["load_recipe", "parse_recipe_text"]

# EOF
