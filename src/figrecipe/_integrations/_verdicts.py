#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which p value of a comparison is shown, and which stars.

A comparison that belongs to a family of tests holds two p values: that of the
single test, and the one adjusted for the family. The adjusted one is shown.
"""

import math
from typing import Any, Dict, Optional

import numpy as np

__all__ = ["P_KEYS", "mark_text", "shown_p_value", "shown_stars", "stars_disagree"]

#: Where the p value is looked up, the adjusted ones first. ``pvalue`` in the
#: tables of posthoc_tukey, posthoc_games_howell and posthoc_dunnett is adjusted
#: too. ``p_unadjusted`` is left out on purpose.
P_KEYS = ("pvalue_adjusted", "p_adjusted", "p_adj", "pvalue", "p_value")

#: What the test itself decided, at its own level.
_VERDICT_KEYS = ("rejected", "reject", "significant")
_STAR_KEYS = ("stars", "pstars", "formatted")
_NOT_SIGNIFICANT = ("ns", "n.s.")


def shown_p_value(comp: Dict[str, Any]) -> Optional[float]:
    """The p value to show: the adjusted one if there is one, or None."""
    for key in P_KEYS:
        value = comp.get(key)
        if value is not None and not math.isnan(value):
            return float(value)
    return None


def _p_to_stars(p_value: float, ns_symbol: bool = True) -> str:
    """Convert p-value to significance stars."""
    if p_value < 0.001:
        return "***"
    elif p_value < 0.01:
        return "**"
    elif p_value < 0.05:
        return "*"
    return "ns" if ns_symbol else ""


def _verdict(comp: Dict[str, Any]) -> Optional[bool]:
    """Whether the test found a difference, or None when it does not say."""
    for key in _VERDICT_KEYS:
        if isinstance(comp.get(key), (bool, np.bool_)):
            return bool(comp[key])
    return None


def _carried_stars(comp: Dict[str, Any]) -> str:
    return next((str(comp[key]) for key in _STAR_KEYS if comp.get(key)), "")


def _stars_from_p(comp: Dict[str, Any], ns_symbol: str) -> str:
    """The stars of the shown p value, never against the verdict of the test."""
    p_value = shown_p_value(comp)
    if _verdict(comp) is False:
        return ns_symbol
    if p_value is None:
        return ""
    if p_value >= 0.05 and _verdict(comp):
        return ""  # rejected at a level above 0.05: neither "ns" nor a star is true
    return _p_to_stars(p_value, ns_symbol=False) or ns_symbol


def stars_disagree(comp: Dict[str, Any]) -> bool:
    """Whether the stars in a comparison say something else than its p value.

    ``correct_holm`` and the like left the stars of the single test in the row
    until scitex-stats 1.5.2.
    """
    carried = _carried_stars(comp)
    if carried not in _NOT_SIGNIFICANT and set(carried) != {"*"}:
        return False  # none, or a text of its own
    if shown_p_value(comp) is None and _verdict(comp) is None:
        return False
    right = _stars_from_p(comp, "ns")
    if carried in _NOT_SIGNIFICANT:
        return right != "ns"
    return min(len(carried), 3) != right.count("*")


def shown_stars(comp: Dict[str, Any], ns_symbol: str = "ns") -> str:
    """The stars to show: the ones carried if they are right, or the right ones."""
    if _carried_stars(comp) and not stars_disagree(comp):
        return _carried_stars(comp)
    return _stars_from_p(comp, ns_symbol)


def mark_text(comp: Dict[str, Any], style: str = "stars") -> Optional[str]:
    """The text over a bracket. None leaves it to the p value and the style."""
    p_value = shown_p_value(comp)
    if style == "stars":
        if _carried_stars(comp) and not stars_disagree(comp):
            return _carried_stars(comp)
        stars = _stars_from_p(comp, "n.s.")
        by_p = p_value is not None and (stars == "n.s.") == (p_value >= 0.05)
        if stars and by_p:
            return None
        return stars or _p_text(p_value)
    if style == "both" and p_value is not None:
        stars = shown_stars(comp, "n.s.")
        return f"{stars} ({_p_text(p_value)})" if stars else _p_text(p_value)
    return None


def _p_text(p_value: Optional[float]) -> Optional[str]:
    if p_value is None:
        return None
    return (
        r"$\it{p}$ < 0.001" if p_value < 0.001 else rf"$\it{{p}}$ = {p_value:.3f}"
    )


# EOF
