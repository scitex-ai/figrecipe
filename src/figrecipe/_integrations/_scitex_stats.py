#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Integration with scitex.stats for statistical results."""

import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# Check if scitex.stats is available
from scitex_dev import try_import_optional

scitex_stats = try_import_optional("scitex_stats", extra="scitex", pkg="figrecipe")
SCITEX_STATS_AVAILABLE = scitex_stats is not None


def from_scitex_stats(
    stats_result: Union[Dict[str, Any], List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Convert scitex.stats result(s) to figrecipe stats format.

    Parameters
    ----------
    stats_result : dict or list of dict
        Statistical result(s) from scitex.stats. Supports:
        - Single comparison dict
        - List of comparison dicts
        - scitex.stats flat format: {name, method, p_value, effect_size, ci95}
        - scitex.stats nested format: {method: {name}, results: {p_value}}

    Returns
    -------
    dict
        Figrecipe-compatible stats dict with 'comparisons' list.

    Examples
    --------
    >>> from scitex import stats
    >>> result = stats.ttest_ind(x, y)
    >>> fr_stats = from_scitex_stats(result)
    >>> fig.set_stats(fr_stats)

    >>> # Or for multiple comparisons
    >>> results = [stats.ttest_ind(a, b), stats.ttest_ind(a, c)]
    >>> fr_stats = from_scitex_stats(results)
    """
    # Normalize to list
    if isinstance(stats_result, dict):
        results = [stats_result]
    else:
        results = list(stats_result)

    comparisons = []
    for result in results:
        comp = _convert_single_result(result)
        if comp:
            comparisons.append(comp)

    return {"comparisons": comparisons}


def _convert_single_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a single scitex.stats result to figrecipe format."""
    # Handle flat format (legacy or from load_statsz)
    if "p_value" in result and "results" not in result:
        return _convert_flat_format(result)

    # Handle nested format (from test functions)
    if "results" in result:
        return _convert_nested_format(result)

    # Handle already-converted format
    if "comparisons" in result:
        # Already in figrecipe format, return first comparison
        comps = result.get("comparisons", [])
        return comps[0] if comps else {}

    return {}


def _copy_places(result: Dict[str, Any], comp: Dict[str, Any]) -> None:
    """Keep what says where a comparison belongs: its groups or its x values."""
    for key in ("groups", "x1", "x2"):
        if key in result:
            comp[key] = result[key]


def _convert_flat_format(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert flat scitex.stats format."""
    p_value = result.get("p_value")
    stars = result.get("formatted") or result.get("stars")
    if not stars and p_value is not None:
        stars = _p_to_stars(p_value)

    comp = {
        "name": result.get("name", "comparison"),
        "p_value": p_value,
        "stars": stars,
        "method": result.get("method", ""),
    }

    _copy_places(result, comp)

    # Handle effect size
    es = result.get("effect_size")
    if es is not None:
        ci = result.get("ci95", [])
        if isinstance(es, (int, float)):
            comp["effect_size"] = {
                "name": "d",
                "value": float(es),
            }
            if len(ci) >= 2:
                comp["effect_size"]["ci_lower"] = ci[0]
                comp["effect_size"]["ci_upper"] = ci[1]
        elif isinstance(es, dict):
            comp["effect_size"] = es

    return comp


def _convert_nested_format(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert nested scitex.stats format."""
    method_data = result.get("method", {})
    results_data = result.get("results", {})

    method_name = (
        method_data.get("name", "")
        if isinstance(method_data, dict)
        else str(method_data)
    )
    p_value = results_data.get("p_value")
    stars = _p_to_stars(p_value) if p_value is not None else ""

    comp = {
        "name": result.get("name", "comparison"),
        "p_value": p_value,
        "stars": stars,
        "method": method_name,
    }

    _copy_places(result, comp)

    # Handle effect size from results
    es_data = results_data.get("effect_size")
    if es_data:
        if isinstance(es_data, dict):
            comp["effect_size"] = es_data
        else:
            comp["effect_size"] = {"name": "d", "value": float(es_data)}

    return comp


def _p_to_stars(p_value: float, ns_symbol: bool = True) -> str:
    """Convert p-value to significance stars."""
    if p_value < 0.001:
        return "***"
    elif p_value < 0.01:
        return "**"
    elif p_value < 0.05:
        return "*"
    return "ns" if ns_symbol else ""


def load_stats_bundle(path: Union[str, Path]) -> Dict[str, Any]:
    """Load stats from a scitex.stats bundle file.

    Parameters
    ----------
    path : str or Path
        Path to .statsz or .zip bundle file.

    Returns
    -------
    dict
        Figrecipe-compatible stats dict.

    Raises
    ------
    ImportError
        If scitex.stats is not installed.
    """
    if not SCITEX_STATS_AVAILABLE:
        raise ImportError(
            "scitex.stats is required for bundle loading. "
            "Install with: pip install scitex[stats]"
        )

    data = scitex_stats.load_statsz(path)
    comparisons = data.get("comparisons", [])

    # Convert each comparison
    return from_scitex_stats(comparisons)


def annotate_from_stats(
    ax,
    stats: Dict[str, Any],
    positions: Optional[Dict[str, float]] = None,
    style: str = "stars",
    **kwargs,
) -> List[Any]:
    """Add stat annotations to axes from stats dict.

    Parameters
    ----------
    ax : RecordingAxes
        The axes to annotate.
    stats : dict
        Stats dict with 'comparisons' list. Each comparison should have:
        - name: "Group A vs Group B" (parsed for group names)
        - p_value: float
        - Optional: groups: ["Group A", "Group B"]
        - Optional: x1, x2: the x positions themselves
    positions : dict, optional
        Mapping of group names to x positions. If None, a comparison stands
        at its own x1 and x2, or else at the tick labels of the x axis that
        bear the names of its groups. If the axis has none of the names, the
        groups are taken as 0, 1, 2, ... in the order in which they appear,
        with a warning. A comparison whose place stays unknown is not drawn,
        with a warning.
    style : str
        Annotation style: "stars", "p_value", "both".
    **kwargs
        Additional arguments passed to add_stat_annotation().

    Returns
    -------
    list
        List of artist objects created.

    Examples
    --------
    >>> stats = from_scitex_stats(result)
    >>> annotate_from_stats(ax, stats, positions={"Control": 0, "Treatment": 1})
    """
    comparisons = stats.get("comparisons", [])
    if not comparisons:
        return []

    places = _place_comparisons(ax, comparisons, positions)

    artists = []
    y_offset = 0

    for comp, (x1, x2) in zip(comparisons, places):
        if x1 is None or x2 is None:
            warnings.warn(
                f"annotate_from_stats: no x position for the comparison "
                f"{comp.get('name', '')!r}, so its mark is not drawn. Name its "
                "two groups and pass positions={name: x}, or give x1 and x2.",
                UserWarning,
                stacklevel=2,
            )
            continue

        # Calculate y position (stack annotations)
        y = kwargs.pop("y", None)
        if y is None:
            # Auto-calculate based on data
            ylim = ax.get_ylim() if hasattr(ax, "get_ylim") else (0, 1)
            y = ylim[1] + (ylim[1] - ylim[0]) * 0.05 * (1 + y_offset)
            y_offset += 1

        # Add annotation
        result = ax.add_stat_annotation(
            x1,
            x2,
            p_value=comp.get("p_value"),
            text=comp.get("stars") if style == "stars" else None,
            y=y,
            style=style,
            id=comp.get("name", "").replace(" ", "_"),
            **kwargs,
        )
        artists.extend(result if isinstance(result, list) else [result])

    return artists


def _group_pairs(comp: Dict[str, Any]) -> List[tuple]:
    """The two groups of a comparison: from ``groups``, then from its name."""
    pairs = []
    groups = comp.get("groups")
    if groups is not None and len(groups) >= 2:
        pairs.append((groups[0], groups[1]))
    parts = comp.get("name", "").split(" vs ")
    if len(parts) >= 2:
        pairs.append((parts[0].strip(), parts[1].strip()))
    return pairs


def _pair_position(comp: Dict[str, Any], positions: Dict[Any, float]) -> tuple:
    """The x positions of the groups of a comparison, or (None, None)."""
    for first, second in _group_pairs(comp):
        if positions.get(first) is not None and positions.get(second) is not None:
            return positions[first], positions[second]
    return None, None


def _own_position(comp: Dict[str, Any]) -> tuple:
    """The x positions that a comparison itself gives, or (None, None)."""
    if "x1" in comp and "x2" in comp:
        return comp["x1"], comp["x2"]
    return None, None


def _positions_from_axis(ax, names: List[Any]) -> Dict[Any, float]:
    """Groups whose name stands exactly once under the x axis, with its place."""
    mpl_ax = getattr(ax, "_ax", ax)
    ticks = mpl_ax.get_xticks()
    labels = mpl_ax.xaxis.get_major_formatter().format_ticks(ticks)
    labels = [str(label).strip() for label in labels]
    return {
        name: float(ticks[labels.index(str(name))])
        for name in names
        if labels.count(str(name)) == 1
    }


def _place_comparisons(
    ax,
    comparisons: List[Dict[str, Any]],
    positions: Optional[Dict[Any, float]],
) -> List[tuple]:
    """The (x1, x2) of each comparison, (None, None) where it is unknown."""
    if positions is not None:
        given = [_pair_position(comp, positions) for comp in comparisons]
        return [
            place if None not in place else _own_position(comp)
            for comp, place in zip(comparisons, given)
        ]

    places = [_own_position(comp) for comp in comparisons]
    open_ones = [c for c, place in zip(comparisons, places) if None in place]
    if not open_ones:
        return places

    pairs = [_group_pairs(comp) for comp in open_ones]
    found = _positions_from_axis(
        ax, [name for comp_pairs in pairs for pair in comp_pairs for name in pair]
    )
    if not found:
        names = dict.fromkeys(name for p in pairs if p for name in p[0])
        found = {name: float(i) for i, name in enumerate(names)}
        if found:
            _warn_assumed(", ".join(f"{n}={x:g}" for n, x in found.items()))
    places = [
        _pair_position(comp, found) if None in place else place
        for comp, place in zip(comparisons, places)
    ]
    if len(comparisons) == 1 and not pairs[0]:
        _warn_assumed("0 and 1 for its two groups")
        return [(0, 1)]
    return places


def _warn_assumed(assumed: str) -> None:
    warnings.warn(
        "annotate_from_stats: the tick labels of the x axis do not name the "
        f"groups, so these positions are assumed: {assumed}. "
        "Pass positions={name: x} to set them.",
        UserWarning,
        stacklevel=4,
    )


__all__ = [
    "SCITEX_STATS_AVAILABLE",
    "from_scitex_stats",
    "load_stats_bundle",
    "annotate_from_stats",
]
