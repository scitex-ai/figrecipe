#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared utilities for recipe serialization."""

import os
from pathlib import Path
from typing import Any

import numpy as np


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


def claim_link_name(claimed: dict, source: Path, panel_prefix: str) -> str:
    """Return a data-dir filename for *source* that no other source holds.

    The bare source name is kept for the first claimant (so existing composed
    recipes keep their file names). A different source that wants the same
    name gets the panel label prefixed (``B_barh_000_width.csv``), then a
    numeric suffix if even that is taken. The same source always maps to the
    same name, so a panel that references one file twice links it once.

    *claimed* maps name -> resolved source and is updated in place.
    """
    resolved = Path(source).resolve()
    name = Path(source).name
    candidates = [name]
    if panel_prefix:
        candidates.append(f"{panel_prefix}{name}")
    stem, suffix = os.path.splitext(candidates[-1])
    candidates += [f"{stem}_{i}{suffix}" for i in range(2, 1000)]
    for candidate in candidates:
        holder = claimed.get(candidate)
        if holder is None or holder == resolved:
            claimed[candidate] = resolved
            return candidate
    raise RuntimeError(f"no free data-file name for {source}")


def _link_source_data(source: Path, target: Path) -> None:
    """Link from the physical output parent without removing its own source."""
    source = source.resolve(strict=True)
    parent = target.parent.resolve(strict=True)
    if not target.is_symlink() and target.exists() and target.samefile(source):
        return
    relative = os.path.relpath(source, parent)
    if target.is_symlink() or target.exists():
        target.unlink()
    target.symlink_to(relative)
