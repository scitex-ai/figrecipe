#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Reconcile legacy mismatched tick recipes on reproduce.

figrecipe < 0.29.4 could serialize tick POSITIONS with a different count than
the labels (e.g. positions ``[0, 1]`` vs labels ``['8','16','24']``), so on
replay matplotlib raises "The number of FixedLocator locations (N) ... does not
match the number of labels (M)" and the axis renders garbled.

Two mismatches are possible, and they are NOT the same problem:

``set_[xy]ticks(positions, labels=...)``
    Both sequences are authored and index-paired, so truncating to the common
    length keeps every surviving label on a position its author chose. Entries
    are lost from the tail; nothing is moved. Applied, with a warning.

``set_[xy]ticklabels(labels)``
    Only the labels are authored — the positions come from whatever the axis
    happens to carry at replay time, typically matplotlib's automatic ticks.
    Truncating the labels onto those positions yields an axis that is not
    degraded but WRONG, and that looks fine: 19 category labels become 10
    labels sitting on auto positions no one authored. For a scientific figure
    that is the worst outcome, because a blank axis reads as broken while a
    mislabeled axis reads as data. So the call is DROPPED and the axis keeps
    its default ticks — honest degradation instead of invented placement.
    "Positions" here are the ones the labels actually land on: every fixed
    location, or only the IN-VIEW ticks of an automatic locator (see
    ``_positions_labels_land_on``). When that count equals the label count the
    call is replayed verbatim, which reproduces the live figure exactly.

Re-save a recipe with a current figrecipe for a faithful round-trip; current
figrecipe pairs positions with labels and reaches neither branch.
"""

import warnings
from typing import Any, Dict, Tuple

from ._replay_action import ReplayArgs
from ._warnings import ReplayFailureWarning


def _warn(message: str) -> None:
    """Report a tick call this replay could not carry out faithfully.

    Categorised as :class:`ReplayFailureWarning` rather than a bare
    ``UserWarning``, because that is what it is: a recorded call that did not
    replay as authored. Two things follow, neither of which was possible while
    it was uncategorised —

    - ``validate_recipe`` quotes replay failures as the CAUSE of a failed
      reproducibility check, so a dropped tick call now explains the pixel
      difference it produced instead of leaving the user with an MSE;
    - ``filterwarnings("error", ReplayFailureWarning)`` makes it fatal for
      callers who want that, which is the right default in a manuscript
      pipeline where a silently relabelled axis is worse than a hard stop.

    ``ReplayFailureWarning`` subclasses ``UserWarning``, so anything already
    filtering or asserting on ``UserWarning`` keeps working unchanged.
    """
    warnings.warn(message, ReplayFailureWarning, stacklevel=3)


def _positions_labels_land_on(ax: Any, axis: str) -> list:
    """The tick positions a ``set_[xy]ticklabels`` call would label, in order.

    With a ``FixedLocator`` (after ``set_[xy]ticks``) matplotlib pairs labels
    with EVERY fixed location, so all of them count. Otherwise (``AutoLocator``
    and friends) matplotlib installs a ``FixedFormatter`` that labels the
    ticks INSIDE THE VIEW by index; the locator's out-of-view padding ticks
    (``-1`` and ``3`` for bars at ``0..2``) are never drawn and never take a
    label. Counting them made ``barh([0, 1, 2], w); set_yticklabels(three)``
    look like "3 labels for 5 ticks", so a correctly labelled live figure was
    replayed with its labels DROPPED and failed its own reproducibility check.
    """
    from matplotlib.ticker import FixedLocator

    axis_obj = getattr(ax, f"{axis}axis")
    ticks = list(getattr(ax, f"get_{axis}ticks")())
    if isinstance(axis_obj.get_major_locator(), FixedLocator):
        return ticks
    lo, hi = sorted(getattr(ax, f"get_{axis}lim")())  # unstales autoscale
    tol = 1e-10 * max(abs(hi - lo), 1.0)
    return [t for t in ticks if lo - tol <= t <= hi + tol]


def heal_tick_call(
    ax: Any, method_name: str, args: Tuple, kwargs: Dict[str, Any]
) -> ReplayArgs:
    """Inspect one recorded tick call and say how to replay it.

    Returns a :class:`ReplayArgs`. Callers MUST honour ``action``: an ``APPLY``
    result carries the (possibly adjusted) arguments to call with, and a
    ``SKIP`` result means the call must not be made at all.
    """
    if method_name in ("set_xticks", "set_yticks") and "labels" in kwargs:
        pos = args[0] if args else None
        labels = kwargs.get("labels")
        if pos is not None and labels is not None and len(pos) != len(labels):
            n = min(len(pos), len(labels))
            dropped = max(len(pos), len(labels)) - n
            reason = (
                f"figrecipe: this recipe records {method_name} with "
                f"{len(pos)} tick positions but {len(labels)} labels. "
                f"Positions and labels are paired in order, so both are "
                f"truncated to {n} — every surviving label stays on a position "
                f"the recipe authored, and {dropped} trailing "
                f"{'entry is' if dropped == 1 else 'entries are'} dropped. "
                f"Re-save with a current figrecipe for a faithful round-trip."
            )
            _warn(reason)
            return ReplayArgs.apply(
                args=(list(pos)[:n],) + tuple(args[1:]),
                kwargs={**kwargs, "labels": list(labels)[:n]},
                reason=reason,
            )

    elif method_name in ("set_xticklabels", "set_yticklabels") and args:
        labels = args[0]
        axis = method_name[4]  # 'x' or 'y'
        cur = _positions_labels_land_on(ax, axis)
        if labels is not None and len(labels) != len(cur):
            reason = (
                f"figrecipe: DROPPING {method_name} from this recipe. It "
                f"records {len(labels)} labels but the axis carries "
                f"{len(cur)} tick position(s) at replay, and the recipe does "
                f"not say where those labels belong. Placing them on the "
                f"current positions would MISLABEL the {axis} axis with values "
                f"no one authored, which looks correct and is not, so the axis "
                f"keeps its default ticks instead. Re-save with a current "
                f"figrecipe to restore the intended labels."
            )
            _warn(reason)
            return ReplayArgs.skip(args=args, kwargs=kwargs, reason=reason)

    return ReplayArgs.apply(args=args, kwargs=kwargs)


__all__ = [
    "heal_tick_call",
]
