#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which p value of a comparison is shown, and which stars.

A comparison that belongs to a family of tests holds two p values: that of the
single test, and the one adjusted for the family. The adjusted one is shown. If
it is there but holds no number, nothing is shown: never the other one instead.
"""

import re
from typing import Any, Dict, Mapping, Optional

import numpy as np

__all__ = [
    "P_KEYS",
    "adjusted_key",
    "in_own_spelling",
    "mark_text",
    "shown_p_value",
    "shown_stars",
    "stars_disagree",
    "why_no_p_value",
]

#: Where the p value is looked up, the adjusted ones first. ``pvalue`` in the
#: tables of posthoc_tukey, posthoc_games_howell and posthoc_dunnett is adjusted
#: too. ``p_unadjusted`` is left out on purpose.
P_KEYS = ("pvalue_adjusted", "p_adjusted", "p_adj", "pvalue", "p_value")
_ADJUSTED_KEYS, _PLAIN_KEYS = P_KEYS[:3], P_KEYS[3:]

#: The adjusted p value in the tables of other packages, without regard to case
#: and signs: p-corr, padj, p.adjust, p_holm, pvals_corrected, q_value, ...
_ADJUSTED_ELSEWHERE = re.compile(
    r"p(val(ue)?s?)?(adj(ust(ed)?)?|corr(ected)?|holm|bonf(erroni)?|sidak|tukey"
    r"|fdr(bh|by)?|bh|by)"
    r"|(adj(usted)?|corr(ected)?)p(val(ue)?s?)?"
    r"|q(val(ue)?s?)"
)
_NO_VALUE = ("", "na", "nan", "none", "null")

#: What the test itself decided, at its own level.
_VERDICT_KEYS = ("rejected", "reject", "significant")
_STAR_KEYS = ("stars", "pstars", "formatted")
_NOT_SIGNIFICANT = ("ns", "n.s.", "n.s")


def _number(value: Any) -> Optional[float]:
    """A p value as a number, or None if it is none."""
    if value is None or isinstance(value, (bool, np.bool_)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None  # also None for NaN


def _is_a_setting(value: Any) -> bool:
    """Whether a column says how it was corrected: p_adjust="holm", or a flag."""
    if isinstance(value, str):
        return _number(value) is None and (
            value.strip().lower() not in _NO_VALUE
            and re.search("[a-zA-Z]", value) is not None
        )
    return isinstance(value, (bool, np.bool_))


def adjusted_key(comp: Mapping[str, Any]) -> Optional[str]:
    """Where a comparison holds its adjusted p value, with or without a number."""
    keys = [key for key in _ADJUSTED_KEYS if key in comp]
    for key, value in comp.items():
        bare = re.sub("[^a-z]", "", str(key).lower())
        if key not in keys and _ADJUSTED_ELSEWHERE.fullmatch(bare):
            if not _is_a_setting(value):
                keys.append(key)
    with_number = (key for key in keys if _number(comp[key]) is not None)
    return next(with_number, keys[0] if keys else None)


def shown_p_value(comp: Mapping[str, Any]) -> Optional[float]:
    """The p value to show: the adjusted one if there is one, or None.

    None also where the adjusted one is there without a number (NaN, None): the
    value before the correction would claim more than the test does.
    """
    key = adjusted_key(comp)
    if key is not None:
        return _number(comp[key])
    numbers = (_number(comp.get(key)) for key in _PLAIN_KEYS)
    return next((number for number in numbers if number is not None), None)


def _is_undefined(comp: Mapping[str, Any]) -> bool:
    """Whether a p value was asked for and could not be had."""
    if shown_p_value(comp) is not None:
        return False
    return adjusted_key(comp) is not None or any(
        comp.get(key) is not None for key in _PLAIN_KEYS
    )


def why_no_p_value(comp: Mapping[str, Any]) -> str:
    """The end of a sentence about a comparison without a p value to show."""
    key = adjusted_key(comp)
    if key is not None:
        return (
            f"holds no number as its adjusted p value ({key}: {comp[key]!r}); the p "
            "value before the correction is not shown in its place"
        )
    key = next((key for key in _PLAIN_KEYS if comp.get(key) is not None), None)
    if key is not None:
        return f"holds no number as its p value ({key}: {comp[key]!r})"
    return f"has no p value (none of {', '.join(P_KEYS)})"


def in_own_spelling(text: str, ns_symbol: str = "n.s.") -> str:
    """The text of a mark, with "not significant" written as everywhere here.

    Packages write "ns" or "n.s." or nothing: two panels must not differ by that.
    """
    return ns_symbol if text.strip().lower() in _NOT_SIGNIFICANT else text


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
    """Whether the test found a difference, or None when it does not say.

    Where it says both, it did not.
    """
    said = []
    for key in _VERDICT_KEYS:
        value = comp.get(key)
        if isinstance(value, str):
            value = {"true": True, "false": False}.get(value.strip().lower())
        if value is not None and value in (0, 1):
            said.append(bool(value))
    return all(said) if said else None


def _carried_stars(comp: Dict[str, Any]) -> str:
    carried = next((str(comp[key]) for key in _STAR_KEYS if comp.get(key)), "")
    return in_own_spelling(carried, "ns")


def _stars_from_p(comp: Dict[str, Any], ns_symbol: str) -> str:
    """The stars of the shown p value, never against the verdict of the test."""
    p_value = shown_p_value(comp)
    if _is_undefined(comp):
        return ""  # nothing was found out, which is not the same as "ns"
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
    if not carried:
        return False
    if _is_undefined(comp):
        return True
    if carried != "ns" and set(carried) != {"*"}:
        # A text of its own. It may hold the p value before the correction.
        return adjusted_key(comp) is not None or (
            _verdict(comp) is False and "*" in carried
        )
    if shown_p_value(comp) is None and _verdict(comp) is None:
        return False
    right = _stars_from_p(comp, "ns")
    if carried == "ns":
        return right != "ns"
    return min(len(carried), 3) != right.count("*")


def shown_stars(comp: Dict[str, Any], ns_symbol: str = "ns") -> str:
    """The stars to show: the ones carried if they are right, or the right ones."""
    if _carried_stars(comp) and not stars_disagree(comp):
        return in_own_spelling(_carried_stars(comp), ns_symbol)
    return _stars_from_p(comp, ns_symbol)


def mark_text(comp: Dict[str, Any], style: str = "stars") -> Optional[str]:
    """The text over a bracket. None leaves it to the p value and the style."""
    p_value = shown_p_value(comp)
    if style == "stars":
        if _carried_stars(comp) and not stars_disagree(comp):
            from .._wrappers._stat_annotation import p_to_stars

            carried = in_own_spelling(_carried_stars(comp))
            # The same as from the p value: drawn by it, in the weight of the style.
            if p_value is not None and carried == p_to_stars(p_value):
                return None
            return carried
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
    return r"$\it{p}$ < 0.001" if p_value < 0.001 else rf"$\it{{p}}$ = {p_value:.3f}"


# EOF
