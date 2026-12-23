#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which recorded call drew an artist, and how the editor names that call.

An edit in the editor reaches the artists of one call. They are found by the
call each artist was drawn by, noted when it is drawn and when it is replayed,
and never by counting artists: a reference line or an artist without a record
would shift the count.

A call is named by its id. Panels of a composed figure often repeat an id; such
a call is named by its place as well.
"""

from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from ._artists import _is_artist

_ATTRIBUTE = "_figrecipe_call"
_PANEL = "_figrecipe_panel"


def _artists(result: Any, depth: int = 0) -> List[Any]:
    if result is None or depth > 3:
        return []
    if isinstance(result, dict):
        result = list(result.values())
    if isinstance(result, (list, tuple, set, frozenset)):
        return [a for item in result for a in _artists(item, depth + 1)]
    return [result] if _is_artist(result) else []


def note_call(call: Any, result: Any) -> None:
    """Remember on each artist of ``result`` that ``call`` drew it."""
    for artist in _artists(result):
        try:
            setattr(artist, _ATTRIBUTE, call)
        except AttributeError:
            continue


def call_of(artist: Any) -> Optional[Any]:
    """The recorded call that drew ``artist``, or None."""
    return getattr(artist, _ATTRIBUTE, None)


def note_panel(ax: Any, ax_record: Any) -> None:
    """Remember on a replayed axes which panel of the recipe it shows."""
    setattr(ax, _PANEL, ax_record)


def panel_of(ax: Any) -> Optional[Any]:
    """The panel record a replayed axes shows, or None."""
    return getattr(ax, _PANEL, None)


def named_calls(record: Any) -> Dict[str, Tuple[str, Any]]:
    """``{name: (ax_key, call)}`` for every plotting call of a figure record."""
    found = [
        (ax_key, place, call)
        for ax_key, ax_record in getattr(record, "axes", {}).items()
        for place, call in enumerate(getattr(ax_record, "calls", None) or [])
    ]
    times = Counter(call.id for _, _, call in found)
    return {
        call.id if call.id and times[call.id] == 1 else f"{ax_key}:{place}:{call.id}": (
            ax_key,
            call,
        )
        for ax_key, place, call in found
    }


def find_call(record: Any, name: str) -> Optional[Tuple[str, Any]]:
    """``(ax_key, call)`` for a name, or for the first call with that id."""
    calls = named_calls(record)
    if name in calls:
        return calls[name]
    return next((hit for hit in calls.values() if hit[1].id == name), None)


def names_by_call(record: Any) -> Dict[int, str]:
    """``{id(call): name}``, to look up many artists of one record."""
    return {id(call): name for name, (_, call) in named_calls(record).items()}


__all__ = [
    "note_call",
    "call_of",
    "note_panel",
    "panel_of",
    "named_calls",
    "find_call",
    "names_by_call",
]

# EOF
