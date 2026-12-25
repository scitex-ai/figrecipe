#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared helpers for explicit MCP plot tools."""

__all__ = ["AxisLimits", "XValues", "_build_result", "_create", "_parse_stats_results"]

from typing import Any, Dict, List, Optional, Union

#: x values of a tool that draws against x: numbers, dates or labels, or the
#: name of a column in ``data_file``. The meaning is decided in one place, for
#: the MCP tools and the Python API alike: ``figrecipe._api._text_axis``.
XValues = Union[List[Union[float, str]], str]

#: ``xlim`` of such a tool: numbers, or two x values written the same way.
AxisLimits = List[Union[float, str]]


def _build_result(result: Dict[str, Any], sources: str = "") -> Dict[str, Any]:
    said = {"sources": sources} if sources else {}
    return {
        **said,
        "image_path": str(result["image_path"]) if result.get("image_path") else None,
        "recipe_path": str(result["recipe_path"])
        if result.get("recipe_path")
        else None,
        "success": True,
        "warnings": result.get("warnings", []),
    }


def _parse_stats_results(
    stats_results: Optional[List[Dict[str, Any]]],
) -> Optional[List[Dict[str, Any]]]:
    """Convert scitex.stats result dicts to stat_annotations format.

    Accepts output from scitex.stats test functions (e.g. test_ttest_ind,
    test_anova) and converts to the figrecipe stat_annotations list format.

    Each scitex.stats result dict may contain:
        p_value  — float (required). An adjusted one (pvalue_adjusted,
                  p_adjusted, p_adj) goes before it, and no star is drawn
                  against rejected, reject or significant. An adjusted one
                  that is not a number raises ValueError
        x1, x2  — group positions (optional)
        groups, group1 and group2, name "A vs B", ... — the two groups, whose
                  places are read off the x axis if x1 and x2 are absent
        style    — "stars", "p_value", "both", "bracket_only" (optional)
        y        — bracket height (optional, auto-positioned if absent)
        text     — override annotation text (optional)

    A result without places and without groups raises ValueError; only a single
    one is taken to compare the groups at 0 and 1.

    Returns None if stats_results is None or empty.
    """
    if not stats_results:
        return None

    from ..._integrations._comparisons import group_pairs, own_position
    from ..._integrations._verdicts import mark_text, shown_p_value, why_no_p_value

    annotations = []
    for i, res in enumerate(stats_results):
        if not isinstance(res, dict):
            continue
        ann: Dict[str, Any] = {}

        # Extract p_value or pre-formatted text
        if shown_p_value(res) is not None:
            ann["p_value"] = shown_p_value(res)
            text = mark_text(res, str(res.get("style", "stars")))
            if text is not None:
                ann["text"] = text
        elif "text" in res:
            ann["text"] = str(res["text"])
        else:
            raise ValueError(
                f"stats_results: result {i + 1} {why_no_p_value(res)}, and it has "
                "no text. Leave it out, or give its text."
            )

        # Group positions — explicit, or found on the axis by the names
        # (text names an x value, e.g. a date; the text axis places it).
        if own_position(res) != (None, None):
            for key in ("x1", "x2"):
                ann[key] = res[key] if isinstance(res[key], str) else float(res[key])
        elif group_pairs(res):
            ann["pairs"] = group_pairs(res)
        elif len(stats_results) == 1:
            ann["x1"], ann["x2"] = 0.0, 1.0
        else:
            raise ValueError(
                f"stats_results: result {i + 1} does not say which groups it "
                "compares. Add groups=[name, name] or x1 and x2 to each result."
            )

        if "y" in res:
            ann["y"] = float(res["y"])
        if "style" in res:
            ann["style"] = str(res["style"])

        annotations.append(ann)

    return annotations if annotations else None


def _create(
    plot_spec: Dict[str, Any],
    output_path: str,
    *,
    width_mm: float,
    height_mm: float,
    style: str,
    dpi: int,
    xlabel: Optional[str],
    ylabel: Optional[str],
    title: Optional[str],
    caption: Optional[str],
    legend: bool,
    xlim: Optional[AxisLimits],
    ylim: Optional[List[float]],
    stat_annotations: Optional[List[Dict[str, Any]]],
    stats_results: Optional[List[Dict[str, Any]]] = None,
    source_files: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Build a spec dict and delegate to create_figure_from_spec.

    Where the numbers come from is looked up here for every tool alike: in
    ``data_file`` without being asked, and in the ``source_files`` named.
    """
    from ..._api._plot import create_figure_from_spec
    from ..._api._sources import find_sources

    sources = find_sources([plot_spec.get("data_file"), *(source_files or [])])

    # Merge stats_results into stat_annotations (stats_results takes precedence)
    parsed = _parse_stats_results(stats_results)
    effective_annotations = parsed if parsed is not None else stat_annotations

    spec: Dict[str, Any] = {
        "figure": {"width_mm": width_mm, "height_mm": height_mm, "style": style},
        "plots": [plot_spec],
    }
    if xlabel is not None:
        spec["xlabel"] = xlabel
    if ylabel is not None:
        spec["ylabel"] = ylabel
    if title is not None:
        spec["title"] = title
    if caption is not None:
        spec["caption"] = caption
    if legend:
        spec["legend"] = legend
    if xlim is not None:
        spec["xlim"] = xlim
    if ylim is not None:
        spec["ylim"] = ylim
    if effective_annotations:
        spec["stat_annotations"] = effective_annotations

    result = create_figure_from_spec(
        spec=spec,
        output_path=output_path,
        dpi=dpi,
        save_recipe=True,
        show=False,
        sources=sources,
    )
    return _build_result(result, sources.report)


# EOF
