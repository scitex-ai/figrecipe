#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared utilities for recipe serialization."""

import os
from itertools import chain, count
from pathlib import Path
from typing import Any

import numpy as np

from .._host._hosting import is_hosted
from .._host._project_files import in_project, link_beside
from .._utils._numpy_io import _sanitize_trace_id, save_array


def _convert_numpy_types(obj: Any) -> Any:
    """Recursively convert numpy types to Python native types."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.generic):
        # Catch-all for any remaining numpy scalar — np.str_, np.bytes_,
        # np.complex*, np.datetime64, etc. `.item()` returns the native Python
        # equivalent. Labels/ticks coming from a DataFrame column or numpy array
        # commonly arrive as np.str_ / np.float64; without this they reach the
        # YAML representer untouched and crash recipe save (ruamel
        # RepresenterError: cannot represent np.str_(...)).
        return obj.item()
    elif isinstance(obj, dict):
        return {k: _convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        converted = [_convert_numpy_types(item) for item in obj]
        return type(obj)(converted) if isinstance(obj, tuple) else converted
    else:
        return obj


def _sanitize_filename(name: str) -> str:
    """Sanitize a string for safe use in filenames.

    Replaces dots (except for extensions) to avoid Path.with_suffix() issues.
    """
    return name.replace(".", "_")


def claim_data_name(name: str, used: set[str], separator: str) -> str:
    """Choose a deterministic name without changing the recorded call ID."""
    if name not in used:
        used.add(name)
        return name
    for index in count(2):
        candidate = f"{name}{separator}{index}"
        if candidate not in used:
            used.add(candidate)
            return candidate


def iter_csv_calls(axis: dict):
    """Yield each call and its unique flattened CSV key within this axes."""
    used: set[str] = set()
    for call in chain(axis.get("calls", ()), axis.get("decorations", ())):
        base = _sanitize_trace_id(call.get("id", "unknown"))
        yield call, claim_data_name(base, used, "-"), base


def can_reuse_data_links() -> bool:
    """Existing output links can be inspected during an unrestricted save."""
    return not in_project() and not is_hosted()


def in_place_array_sources(data: dict, data_dir: Path) -> dict[str, Path | None]:
    """Reserve backing files inside the destination before any new writes."""
    parent = data_dir.resolve()
    claimed: dict[str, Path | None] = {}
    if can_reuse_data_links() and parent.is_dir():
        claimed.update(
            (path.name, path.resolve())
            for path in parent.iterdir()
            if path.is_symlink() and path.is_file()
        )
    axes = list(data.get("axes", {}).values())
    for axis in axes:
        for call in chain(axis.get("calls", ()), axis.get("decorations", ())):
            for arg in call.get("args", ()):
                if source := arg.get("_source_file"):
                    path = Path(source)
                    if path.parent.resolve() == parent and path.is_file():
                        claimed[path.name] = path.resolve()
        axes.extend(
            panel["axes"] for panel in axis.get("subpanels") or () if panel.get("axes")
        )
    return claimed


def save_claimed_array(data, path: Path, data_format: str, claimed: dict) -> Path:
    """Write an array under a name unused by any array or link in this save."""
    # CSV cannot preserve byte strings verbatim or round-trip these shapes.
    if data_format == "csv" and (
        data.dtype.kind == "S"
        or data.ndim not in (1, 2)
        or (data.ndim == 2 and (data.size == 0 or data.shape[1] == 1))
    ):
        data_format = "npz"
    suffix = {"csv": ".csv", "npz": ".npz"}.get(data_format, ".npy")
    stem = path.stem
    name = f"{stem}{suffix}"
    for index in count(2):
        if name not in claimed:
            claimed[name] = None
            return save_array(data, path.with_name(name), data_format)
        name = f"{stem}_{index}{suffix}"


def claim_link_name(claimed: dict, source: Path, panel_prefix: str) -> str:
    """Return a data-dir filename for *source* that no other source holds.

    The bare source name is kept for the first claimant (so existing composed
    recipes keep their file names). A different source that wants the same
    name gets the panel label prefixed (``B_barh_000_width.csv``), then a
    numeric suffix if even that is taken. The same source always maps to the
    same name, so a panel that references one file twice links it once.

    *claimed* maps name to resolved source, or to None for a newly written
    array. It is updated in place.
    """
    resolved = Path(source).resolve()
    name = Path(source).name
    candidates = [name]
    if panel_prefix:
        candidates.append(f"{panel_prefix}{name}")
    stem, suffix = os.path.splitext(candidates[-1])
    candidates += [f"{stem}_{i}{suffix}" for i in range(2, 1000)]
    for candidate in candidates:
        if candidate not in claimed or claimed[candidate] == resolved:
            claimed[candidate] = resolved
            return candidate
    raise RuntimeError(f"no free data-file name for {source}")


def _link_source_data(source: Path, target: Path) -> None:
    """Link from the physical output parent without removing its own source."""
    source = source.resolve(strict=True)
    parent = target.parent.resolve(strict=True)
    if can_reuse_data_links() or not target.is_symlink():
        if target.is_file() and target.samefile(source):
            return
    relative = os.path.relpath(source, parent)
    link_beside(target, relative)
