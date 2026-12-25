#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which two groups a comparison names, and where they stand on an axis.

A comparison is a plain dict from a statistics package. The two groups have
other keys there from test to test; they are read in one place, here.
"""

from numbers import Real
from typing import Any, Dict, List, Optional

import numpy as np

__all__ = [
    "comparison_label",
    "group_pairs",
    "own_position",
    "pair_position",
    "positions_from_axis",
]

#: The keys of the two groups in the results of scitex-stats.
_PAIR_KEYS = (
    ("group1", "group2"),  # posthoc_test
    ("group_i", "group_j"),  # posthoc_tukey, posthoc_games_howell, run_posthoc
    ("group", "vs_control"),  # posthoc_test(method="dunnett")
    ("treatment", "control"),  # posthoc_dunnett
    ("var_x", "var_y"),  # the tests of two samples
)

#: ``var_x`` and ``var_y`` of a test that was not told the names.
_UNNAMED = ("x", "y")


def _is_name(value: Any) -> bool:
    return isinstance(value, (str, Real))


def group_pairs(comp: Dict[str, Any]) -> List[tuple]:
    """The two groups of a comparison, in every way in which it names them.

    From ``groups``, then from the keys of scitex-stats, then from a name such
    as "A vs B". Anything that is not a name (a number of groups, a list of
    samples) is passed over.
    """
    pairs = []
    groups = comp.get("groups")
    if isinstance(groups, (list, tuple, np.ndarray)) and len(groups) >= 2:
        pairs.append((groups[0], groups[1]))
    pairs += [(comp.get(first), comp.get(second)) for first, second in _PAIR_KEYS]
    parts = str(comp.get("name") or "").split(" vs ")
    if len(parts) >= 2:
        pairs.append((parts[0].strip(), parts[1].strip()))
    return [
        pair
        for pair in pairs
        if _is_name(pair[0]) and _is_name(pair[1]) and pair != _UNNAMED
    ]


def comparison_label(comp: Dict[str, Any], default: str = "") -> str:
    """The name of a comparison, or "A vs B" from its two groups."""
    if comp.get("name"):
        return str(comp["name"])
    pairs = group_pairs(comp)
    return f"{pairs[0][0]} vs {pairs[0][1]}" if pairs else default


def pair_position(comp: Dict[str, Any], positions: Dict[Any, float]) -> tuple:
    """The x positions of the groups of a comparison, or (None, None)."""
    for first, second in group_pairs(comp):
        if positions.get(first) is not None and positions.get(second) is not None:
            return positions[first], positions[second]
    return None, None


def own_position(comp: Dict[str, Any]) -> tuple:
    """The x positions that a comparison itself gives, or (None, None)."""
    if comp.get("x1") is not None and comp.get("x2") is not None:
        return comp["x1"], comp["x2"]
    return None, None


def positions_from_axis(ax, names: Optional[List[Any]]) -> Dict[Any, float]:
    """Groups whose name stands exactly once under the x axis, with its place."""
    mpl_ax = getattr(ax, "_ax", ax)
    ticks = mpl_ax.get_xticks()
    labels = mpl_ax.xaxis.get_major_formatter().format_ticks(ticks)
    labels = [str(label).strip() for label in labels]
    return {
        name: float(ticks[labels.index(str(name))])
        for name in names or []
        if labels.count(str(name)) == 1
    }


# EOF
