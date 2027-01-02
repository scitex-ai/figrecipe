#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recipe metadata inspection (without reproducing the figure).

Extracted from ``_core.py`` -- reading a recipe's metadata is a distinct
concern from replaying it, and keeping it here keeps ``_core.py`` within the
project's per-file line budget.
"""

from pathlib import Path
from typing import Any, Dict, Union

from .._serializer._load import load_recipe_with_version
from .._utils._bundle import bundle_recipe_source


def get_recipe_info(
    path: Union[str, Path], *, include_recipe_version: bool = False
) -> Dict[str, Any]:
    """Get recipe metadata without reproducing, optionally with the source version."""
    with bundle_recipe_source(Path(path)) as recipe_path:
        record, version = load_recipe_with_version(recipe_path, resolve_data=False)

    all_calls = []
    for ax_record in record.axes.values():
        for call in ax_record.calls:
            all_calls.append(
                {
                    "id": call.id,
                    "function": call.function,
                    "n_args": len(call.args),
                    "kwargs": list(call.kwargs.keys()),
                }
            )
        for call in ax_record.decorations:
            all_calls.append(
                {
                    "id": call.id,
                    "function": call.function,
                    "type": "decoration",
                }
            )

    info = {
        "id": record.id,
        "created": record.created,
        "matplotlib_version": record.matplotlib_version,
        "figsize": record.figsize,
        "dpi": record.dpi,
        "n_axes": len(record.axes),
        "calls": all_calls,
    }
    if include_recipe_version:
        info["recipe_version"] = version
    return info


__all__ = ["get_recipe_info"]
