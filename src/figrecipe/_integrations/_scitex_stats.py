#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Integration with scitex.stats for statistical results."""

import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# Check if scitex.stats is available
from scitex_dev import try_import_optional

from ._comparisons import (
    comparison_label,
    group_pairs,
    own_position,
    pair_position,
    positions_from_axis,
)
from ._verdicts import (
    _p_to_stars,  # noqa: F401  (re-exported)
    mark_text,
    shown_p_value,
    shown_stars,
    stars_disagree,
    why_no_p_value,
)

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
        - List of comparison dicts, or a DataFrame with one per row
        - A result with several comparisons under 'comparisons', such as that
          of posthoc_test or run_posthoc: all of them are kept
        - scitex.stats flat format: {name, method, p_value, effect_size, ci95}
        - scitex.stats nested format: {method: {name}, results: {p_value}}

    Returns
    -------
    dict
        Figrecipe-compatible stats dict with 'comparisons' list. ``p_value`` is
        the p value adjusted for the family of tests where there is one, and
        otherwise the one given: nothing is corrected here. A result without a
        p value, or whose adjusted p value is not a number, is left out, with a
        warning.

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
    comparisons = []
    for result in _single_results(stats_result):
        comp = _convert_single_result(result)
        if comp:
            comparisons.append(comp)
        else:
            warnings.warn(
                f"from_scitex_stats: the result {comparison_label(result)!r} "
                f"{why_no_p_value(_values(result))}, so it is left out. "
                f"Its keys: {', '.join(map(str, result))}.",
                UserWarning,
                stacklevel=2,
            )

    return {"comparisons": comparisons}


def _single_results(stats_result: Any) -> List[Dict[str, Any]]:
    """Every single comparison in a result, a list of results or a DataFrame."""
    if hasattr(stats_result, "to_dict") and hasattr(stats_result, "columns"):
        stats_result = stats_result.to_dict("records")
    if isinstance(stats_result, dict):
        stats_result = [stats_result]
    singles = []
    for result in stats_result:
        if "comparisons" in result:
            method = result.get("method")
            shared = {"method": method} if isinstance(method, str) else {}
            singles += [{**shared, **comp} for comp in result["comparisons"] or []]
        else:
            singles.append(result)
    return singles


def _values(result: Dict[str, Any]) -> Dict[str, Any]:
    """The p values, stars and verdict of a result, also of a nested one.

    A correction made afterwards stands beside ``results``, not in it.
    """
    if not isinstance(result.get("results"), dict):
        return result
    return {**result, **result["results"]}


def _convert_single_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a single scitex.stats result to figrecipe format."""
    values = _values(result)
    if shown_p_value(values) is None and not (
        values.get("stars") and shown_stars(values)
    ):
        return {}

    # Handle nested format (from test functions)
    if "results" in result:
        return _convert_nested_format(result)

    # Handle flat format (legacy, from load_statsz, or a row of a post-hoc test)
    return _convert_flat_format(result)


def _copy_verdict(result: Dict[str, Any], comp: Dict[str, Any]) -> None:
    """Keep what the test decided, so that no star is drawn against it."""
    for key in ("rejected", "reject", "significant"):
        if key in result:
            comp[key] = result[key]


def _copy_places(result: Dict[str, Any], comp: Dict[str, Any]) -> None:
    """Keep what says where a comparison belongs: its groups or its x values."""
    pairs = group_pairs({**result, "name": None})
    if pairs:
        comp["groups"] = list(pairs[0])
    for key in ("x1", "x2"):
        if key in result:
            comp[key] = result[key]


def _convert_flat_format(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert flat scitex.stats format."""
    comp = {
        "name": comparison_label(result, "comparison"),
        "p_value": shown_p_value(result),
        "stars": shown_stars(result),
        "method": result.get("method", ""),
    }

    _copy_places(result, comp)
    _copy_verdict(result, comp)

    # Handle effect size
    es = result.get("effect_size")
    if es is not None:
        ci = result.get("ci95", [])
        if isinstance(es, (int, float)):
            comp["effect_size"] = {
                "name": result.get("effect_size_metric") or "d",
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
    values = _values(result)

    method_name = (
        method_data.get("name", "")
        if isinstance(method_data, dict)
        else str(method_data)
    )
    comp = {
        "name": comparison_label(result, "comparison"),
        "p_value": shown_p_value(values),
        "stars": shown_stars(values),
        "method": method_name,
    }

    _copy_places(result, comp)
    _copy_verdict(values, comp)

    # Handle effect size from results
    es_data = results_data.get("effect_size")
    if es_data:
        if isinstance(es_data, dict):
            comp["effect_size"] = es_data
        else:
            comp["effect_size"] = {"name": "d", "value": float(es_data)}

    return comp


def load_stats_bundle(path: Union[str, Path]) -> Dict[str, Any]:
    """Load the results in a stats bundle, as written by scitex_stats.save_stats.

    Until scitex-stats 1.5.3 a result whose p value was not recognised was saved
    with p = 1.0 and a statistic of 0. The two cannot be told apart from a real
    result of that kind, so they are named in a warning and left as they are.

    Parameters
    ----------
    path : str or Path
        Path to the bundle: a folder or a .zip file.

    Returns
    -------
    dict
        Figrecipe-compatible stats dict.

    Raises
    ------
    ImportError
        If scitex-stats or scitex-io is not installed.
    """
    try:
        from scitex_io.bundle import Bundle
    except ImportError as exc:
        raise ImportError(
            "Loading a stats bundle needs scitex-stats and scitex-io. "
            "Install with: pip install 'scitex-stats[bundle]'"
        ) from exc

    stats = Bundle(path).stats
    results = []
    for analysis in stats.analyses if stats else []:
        result = analysis.to_dict()
        name = (result.get("inputs") or {}).get("comparison_name", "comparison")
        results.append({**result, "name": name})
        values = result.get("results") or {}
        if values.get("p_value") == 1.0 and values.get("statistic") == 0:
            warnings.warn(
                f"load_stats_bundle: {name!r} holds p = 1.0 and a statistic of 0. "
                "scitex-stats up to 1.5.3 saved these when it could not read a "
                "result; compare it with the result itself before showing it.",
                UserWarning,
                stacklevel=2,
            )
    return from_scitex_stats(results)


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
        - p_value: float. An adjusted one (pvalue_adjusted, p_adjusted, p_adj)
          goes before it, so a result of posthoc_test can be given as it is.
          If that one is there but is not a number, no mark is drawn, with a
          warning. Plain p values are drawn as given: figrecipe corrects
          nothing for the number of comparisons
        - Optional: stars, drawn if they agree with that p value
        - Optional: rejected, reject or significant: what the test decided; no
          star is drawn against it
        - Optional: groups: ["Group A", "Group B"], or the two groups as
          scitex-stats names them (group1 and group2, group_i and group_j,
          treatment and control, var_x and var_y, ...)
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
                f"{comparison_label(comp)!r}, so its mark is not drawn. Name its "
                "two groups and pass positions={name: x}, or give x1 and x2.",
                UserWarning,
                stacklevel=2,
            )
            continue

        if not _has_something_to_show(comp):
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
            p_value=shown_p_value(comp),
            text=mark_text(comp, style),
            y=y,
            style=style,
            id=comparison_label(comp).replace(" ", "_"),
            **kwargs,
        )
        artists.extend(result if isinstance(result, list) else [result])

    return artists


def _has_something_to_show(comp: Dict[str, Any]) -> bool:
    """Say it aloud where a comparison has no p value, or stars that are wrong."""
    said = None
    if shown_p_value(comp) is None and not shown_stars(comp):
        said = f"{why_no_p_value(comp)}, so its mark is not drawn."
    elif stars_disagree(comp):
        said = (
            f"carries stars or a text that do not agree with its p value ({shown_p_value(comp)}) "
            f"or its verdict; drawn is {shown_stars(comp) or 'the p value'!r}."
        )
    if said:
        warnings.warn(
            f"annotate_from_stats: the comparison {comparison_label(comp)!r} {said}",
            UserWarning,
            stacklevel=3,
        )
    return "not drawn" not in (said or "")


def _place_comparisons(
    ax,
    comparisons: List[Dict[str, Any]],
    positions: Optional[Dict[Any, float]],
) -> List[tuple]:
    """The (x1, x2) of each comparison, (None, None) where it is unknown."""
    if positions is not None:
        given = [pair_position(comp, positions) for comp in comparisons]
        return [
            place if None not in place else own_position(comp)
            for comp, place in zip(comparisons, given)
        ]

    places = [own_position(comp) for comp in comparisons]
    open_ones = [c for c, place in zip(comparisons, places) if None in place]
    if not open_ones:
        return places

    pairs = [group_pairs(comp) for comp in open_ones]
    found = positions_from_axis(
        ax, [name for comp_pairs in pairs for pair in comp_pairs for name in pair]
    )
    if not found:
        names = dict.fromkeys(name for p in pairs if p for name in p[0])
        found = {name: float(i) for i, name in enumerate(names)}
        if found:
            _warn_assumed(", ".join(f"{n}={x:g}" for n, x in found.items()))
    places = [
        pair_position(comp, found) if None in place else place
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
