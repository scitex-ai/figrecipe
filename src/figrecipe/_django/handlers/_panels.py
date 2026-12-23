#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which panel a request of the Details panel is about.

The page counts panels as ``fig.get_axes()`` does. The recipe names them by
their place in the grid.
"""

from typing import Any, Optional

from ..._recorder._call_artists import panel_of
from ..._utils._grid import grid_id, parse_grid_id


def panel_index(request: Any) -> int:
    """``ax_index`` of a GET request; 0 without one, -1 (no panel) for text."""
    index = request.GET.get("ax_index") or "0"
    return int(index) if index.isdecimal() else -1


def panel_axes(fig: Any, index: int) -> Optional[Any]:
    """The matplotlib axes the page calls ``index``, or None."""
    axes = fig.get_axes()
    return axes[index] if 0 <= index < len(axes) else None


def panel_wrapper(fig: Any, index: int) -> Optional[Any]:
    """The recording axes of a panel, or None when it is not recorded."""
    ax = panel_axes(fig, index)
    return next(
        (w for w in getattr(fig, "flat", ()) if getattr(w, "ax", w) is ax), None
    )


def panel_key(fig: Any, index: int) -> Optional[str]:
    """The recipe's key of a panel, or None when it is not recorded."""
    shown = panel_of(panel_axes(fig, index))
    for key, ax_record in fig.record.axes.items():
        if ax_record is shown:
            return key
    wrapper = panel_wrapper(fig, index)
    if wrapper is None:
        return None
    place = tuple(wrapper.position)
    return next(
        (key for key in fig.record.axes if parse_grid_id(key) == place),
        grid_id(*place),
    )


__all__ = ["panel_index", "panel_axes", "panel_wrapper", "panel_key"]

# EOF
