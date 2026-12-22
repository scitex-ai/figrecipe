#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep ``sharex`` / ``sharey`` of a source figure in a composed figure.

An mm-based composition adds every axes with ``add_axes``, so axes that shared
a scale in their source figure would each autoscale to their own data. With the
inner tick labels hidden, as is usual for a shared axis, the reader then sees
two different scales under one set of numbers.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from .._utils._grid import parse_grid_id


def share_group(mode: Any, ax_key: str) -> Optional[Tuple]:
    """The group of axes that ``ax_key`` shares a scale with, or ``None``.

    ``mode`` is what ``plt.subplots`` takes: ``True`` / ``"all"``, ``"row"``,
    ``"col"``, or ``False`` / ``"none"``.
    """
    if mode is True or mode == "all":
        return ("all",)
    if mode not in ("row", "col"):
        return None
    position = parse_grid_id(ax_key)
    if position is None:
        return None
    return (mode, position[0] if mode == "row" else position[1])


def share_with_source_siblings(
    mpl_ax,
    ax_record,
    source_record,
    src_key: str,
    composed_key: str,
    first_of_group: Dict[Tuple, Tuple[str, Any]],
) -> None:
    """Link ``mpl_ax`` to the first axes of its group in the same source.

    Call it before the replay. The link is recorded on ``ax_record`` so the
    reproducer can rebuild it. ``first_of_group`` belongs to one source panel
    and is updated in place.
    """
    links = {}
    for axis in ("x", "y"):
        group = share_group(getattr(source_record, f"share{axis}", False), src_key)
        if group is None:
            continue
        first = first_of_group.setdefault((axis, *group), (composed_key, mpl_ax))
        if first[1] is not mpl_ax:
            getattr(mpl_ax, f"share{axis}")(first[1])
            links[axis] = first[0]
    ax_record.compose_share = links or None


def share_as_recorded(mpl_ax, ax_record, axes_by_key: Dict[str, Any]) -> None:
    """Rebuild the links that ``share_with_source_siblings`` recorded."""
    for axis, key in (getattr(ax_record, "compose_share", None) or {}).items():
        if key in axes_by_key:
            getattr(mpl_ax, f"share{axis}")(axes_by_key[key])


__all__ = ["share_as_recorded", "share_group", "share_with_source_siblings"]

# EOF
