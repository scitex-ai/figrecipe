#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Axes decoration helpers for declarative plot creation."""

from numbers import Real
from typing import Any, Dict, List


def apply_decorations(ax, spec: Dict[str, Any]) -> None:
    """Apply axes decorations (labels, title, legend, etc.)."""
    if "xlabel" in spec:
        ax.set_xlabel(spec["xlabel"])
    if "ylabel" in spec:
        ax.set_ylabel(spec["ylabel"])
    if "title" in spec:
        ax.set_title(spec["title"])
    if "xlim" in spec:
        ax.set_xlim(spec["xlim"])
    if "ylim" in spec:
        ax.set_ylim(spec["ylim"])

    _apply_tick_customization(ax, spec)

    legend = spec.get("legend")
    if legend:
        ax.legend(**(legend if isinstance(legend, dict) else {}))
    if spec.get("grid"):
        ax.grid(True)
    if "aspect" in spec:
        ax.set_aspect(spec["aspect"])
    if "xscale" in spec:
        ax.set_xscale(spec["xscale"])
    if "yscale" in spec:
        ax.set_yscale(spec["yscale"])

    if "stat_annotations" in spec:
        apply_stat_annotations(ax, spec["stat_annotations"])

    if "annotations" in spec:
        apply_text_annotations(ax, spec["annotations"])


def _apply_tick_customization(ax, spec: Dict[str, Any]) -> None:
    """Apply custom tick positions and labels.

    Goes through ``ax`` itself, not the matplotlib axes beneath it, so the
    ticks are recorded and a saved recipe reproduces them.
    """
    for axis in ("x", "y"):
        ticks = spec.get(f"{axis}ticks")
        if isinstance(ticks, dict):
            positions = ticks.get("positions")
            labels = ticks.get("labels")
        else:
            positions, labels = ticks, None
        if positions is not None and labels is not None:
            getattr(ax, f"set_{axis}ticks")(positions, labels=labels)
        elif positions is not None:
            getattr(ax, f"set_{axis}ticks")(positions)
        elif labels is not None:
            getattr(ax, f"set_{axis}ticklabels")(labels)


def apply_stat_annotations(ax, annotations: List[Dict[str, Any]]) -> None:
    """Apply statistical significance annotations (recorded in the recipe)."""
    for ann in annotations:
        if "pairs" in ann and "x1" not in ann:
            ann = {**ann, **_places_on_axis(ax, ann["pairs"])}
        x1 = ann.get("x1", 0)
        x2 = ann.get("x2", 1)
        y = ann.get("y")
        text = ann.get("text")
        p_value = ann.get("p_value")
        if p_value is not None and (
            isinstance(p_value, bool)
            or not isinstance(p_value, Real)
            or not 0 <= p_value <= 1
        ):
            raise ValueError(
                f"p_value must be a number between 0 and 1; got {p_value!r}."
            )
        style = ann.get("style", "stars")

        ax.add_stat_annotation(
            x1=x1,
            x2=x2,
            y=y,
            text=text,
            p_value=p_value,
            style=style,
        )


def _places_on_axis(ax, pairs: List[tuple]) -> Dict[str, float]:
    """x1 and x2 of a bracket between two groups, from the x tick labels."""
    from .._integrations._comparisons import positions_from_axis

    for pair in pairs:
        found = positions_from_axis(ax, list(pair))
        if len(found) == 2:
            return {"x1": found[pair[0]], "x2": found[pair[1]]}
    names = " and ".join(repr(name) for name in pairs[0])
    raise ValueError(
        f"The groups {names} of a statistical result are not on the x axis. "
        "Name the groups like the x labels, or give x1 and x2."
    )


def apply_text_annotations(ax, annotations: List[Dict[str, Any]]) -> None:
    """Apply text annotations to axes (recorded in the recipe)."""
    for ann in annotations:
        text = ann.get("text", "")
        xy = ann.get("xy", (0.5, 0.5))
        fontsize = ann.get("fontsize", 8)
        ha = ann.get("ha", "center")
        va = ann.get("va", "center")
        color = ann.get("color", "black")
        fontweight = ann.get("fontweight", "normal")

        ax.text(
            xy[0],
            xy[1],
            text,
            fontsize=fontsize,
            ha=ha,
            va=va,
            color=color,
            fontweight=fontweight,
        )


# EOF
