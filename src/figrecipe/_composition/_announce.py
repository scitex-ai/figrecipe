#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Say beforehand which options of ``compose`` change their meaning in 0.59.0."""

import warnings
from typing import Any, Dict

#: ``compose``'s own default; a caller who gives another gap means it.
DEFAULT_GAP_MM = 2.0


def announce_grid_changes(
    kwargs: Dict[str, Any], canvas_size_mm: Any, width_mm: Any, gap_mm: float
) -> None:
    """Warn about the options of a grid that 0.59.0 refuses or begins to honour."""
    refused = sorted(
        name
        for name in kwargs
        if name.startswith(("space_", "margin_")) or name == "constrained_layout"
    )
    if refused:
        warnings.warn(
            f"figrecipe.compose: {', '.join(refused)}: a grid refuses "
            "this from figrecipe 0.59.0 on. Panels then keep the size they were "
            "saved with, and gap_mm sets the space between them.",
            FutureWarning,
            stacklevel=3,
        )
    given = {
        "canvas_size_mm": canvas_size_mm,
        "width_mm": width_mm,
        "gap_mm": None if gap_mm == DEFAULT_GAP_MM else gap_mm,
    }
    ignored = [f"{name}={value}" for name, value in given.items() if value is not None]
    if ignored:
        warnings.warn(
            f"figrecipe.compose: {', '.join(ignored)}: no effect on a grid. "
            "It has one from figrecipe 0.59.0 on, so the figure will change.",
            FutureWarning,
            stacklevel=3,
        )


__all__ = ["announce_grid_changes"]

# EOF
