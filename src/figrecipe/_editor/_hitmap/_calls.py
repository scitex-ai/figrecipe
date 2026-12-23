#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Name, on every hitmap element, the recorded call that drew it."""

import re
from typing import Any, Dict, List

from ..._recorder._call_artists import call_of, names_by_call

# ax{axes index}_{kind}{index in the axes' own list}
_KEY = re.compile(r"^ax(\d+)_([a-z_]*?)(\d+)$")

_LISTS = {
    "line": "lines",
    "bar": "patches",
    "hist": "patches",
    "stairs": "patches",
    "scatter": "collections",
    "fill": "collections",
}


def name_calls(
    axes_list: List[Any], color_map: Dict[str, Dict[str, Any]], record: Any
) -> None:
    """Set ``call_id`` from the artist itself, in place.

    An element without a recorded call, such as a reference line, gets None: it
    must not carry the id of another plot, or an edit would reach that one.
    """
    if record is None:
        return
    names = names_by_call(record)
    for key, entry in color_map.items():
        found = _KEY.match(key)
        if not found or "call_id" not in entry or found[2] not in _LISTS:
            continue
        artists = getattr(axes_list[int(found[1])], _LISTS[found[2]])
        if int(found[3]) >= len(artists):
            continue
        name = names.get(id(call_of(artists[int(found[3])])))
        if name is None and entry.get("type") != found[2]:
            continue  # part of a violin, a box or an error bar: named by its kind
        _set_name(key, entry, name)


def _set_name(key: str, entry: Dict[str, Any], name: Any) -> None:
    label, before = str(entry.get("label", "")), entry["call_id"]
    if before and label.startswith(str(before)):
        entry["label"] = name + label[len(str(before)) :] if name else key
    entry["call_id"] = name


__all__ = ["name_calls"]

# EOF
