#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How much work one figure may ask a host for.

In a host one figure is drawn at a time, so a figure that takes minutes keeps
everybody waiting. The working limit of a turn (``_turn``) ends most of them;
it cannot end one long call into compiled code. The limits here stand in front
of those: how many values, panels and calls a figure has. ``_ranges`` says how
large each number may be, and ``_work`` looks at single calls.

They are far above real figures (the largest recipe found while choosing them
had 1,452 values, 56 calls, 3 panels and 10 levels of nesting), and they hold
inside a host only.
"""

import re
from typing import Any, Iterable, Tuple

from ._hosting import is_hosted
from ._ranges import refuse, short
from ._text import MAX_TEXT

#: Values in a recipe or another description, counted after shared parts are
#: written out, together with the numbers in its data files.
MAX_VALUES = 20_000_000
MAX_DEPTH = 100
MAX_PANELS = 400
MAX_CALLS = 20_000
#: The text of a recipe, and one data file when it is unpacked.
MAX_RECIPE_BYTES = 1_000_000
MAX_DATA_BYTES = 100_000_000

_LEAVES = (str, bytes, int, float, bool, type(None))


def _children(node: Any):
    if isinstance(node, dict):
        return node.values()
    if isinstance(node, (list, tuple)):
        return node
    if hasattr(node, "__dataclass_fields__"):
        return vars(node).values()
    return ()


def check_amount(*given: Any) -> None:
    """Refuse a description that is too large; a no-op outside a host.

    A part that is used in many places (a YAML alias) is counted in each of
    them, because that is what drawing it costs. Every part is visited once.
    """
    if not is_hosted():
        return
    known = {}  # id -> (values, depth) of a finished part
    open_parts = set()
    todo = [(node, False) for node in given]
    while todo:
        node, ready = todo.pop()
        key = id(node)
        if key in known and not ready:
            continue
        if ready:
            open_parts.discard(key)
            values, depth = 1, 0
            for child in _children(node):
                more, below = _measure(child, known)
                values, depth = values + more, max(depth, below + 1)
            if values > MAX_VALUES:
                refuse(f"more than {MAX_VALUES:,} values", short(MAX_VALUES))
            if depth > MAX_DEPTH:
                refuse(f"parts nested {depth} deep", MAX_DEPTH)
            known[key] = (values, depth)
            continue
        if key in open_parts:
            refuse("a part that contains itself", "a description that ends")
        children = _children(node)
        if isinstance(node, (list, tuple)) and all(
            issubclass(kind, _LEAVES) for kind in set(map(type, node))
        ):
            _check_texts(node)
            check_letters(node)
            if len(node) > MAX_VALUES:
                refuse(f"{len(node):,} values", short(MAX_VALUES))
            known[key] = (len(node) + 1, 1)
            continue
        open_parts.add(key)
        todo.append((node, True))
        for child in children:
            if isinstance(child, str):
                _check_texts((child,))
            elif not isinstance(child, _LEAVES):
                todo.append((child, False))


def _check_texts(values: Iterable[Any]) -> None:
    for value in values:
        if isinstance(value, str) and len(value) > MAX_TEXT:
            refuse(f"a text of {len(value):,} letters", short(MAX_TEXT))


def _measure(node: Any, known: dict) -> Tuple[int, int]:
    if isinstance(node, _LEAVES):
        return 1, 0
    if id(node) in known:
        return known[id(node)]
    return weight(node), 0


def weight(value: Any) -> int:
    """How many values an array counts for: a number of eight bytes is one."""
    if getattr(value, "dtype", None) is None:
        return len(value) if isinstance(value, (list, tuple)) else 1
    if value.dtype.kind == "O":
        return max(value.size, 1)
    return max(value.nbytes // 8, 1)


def check_values(number: int) -> None:
    """Refuse too many numbers from data files; a no-op outside a host."""
    if is_hosted() and number > MAX_VALUES:
        refuse(f"{number:,} values", short(MAX_VALUES))


def check_panels(rows: int, columns: int) -> None:
    """Refuse a grid with too many panels; a no-op outside a host."""
    if is_hosted() and rows * columns > MAX_PANELS:
        refuse(f"{rows:,} x {columns:,} panels", f"{MAX_PANELS} panels")


def check_calls(number: int) -> None:
    """Refuse a figure of too many plotting calls; a no-op outside a host."""
    if is_hosted() and number > MAX_CALLS:
        refuse(f"{number:,} plotting calls", short(MAX_CALLS))


def check_bytes(size: int, name: Any, limit: int = MAX_DATA_BYTES) -> None:
    """Refuse a file that is too large to read; a no-op outside a host."""
    if is_hosted() and size > limit:
        refuse(
            f"a file '{getattr(name, 'name', name)}' of {size / 1e6:,.1f} MB",
            f"{limit // 1_000_000} MB",
        )


def check_unpacked(archive: Any, name: Any) -> None:
    """Refuse an ``.npz`` file that is too large when it is unpacked."""
    members = getattr(getattr(archive, "zip", None), "infolist", list)()
    check_bytes(sum(member.file_size for member in members), name)


def check_letters(texts: Any) -> None:
    """Refuse a list of texts that is too large as an array.

    An array of texts keeps room for the longest one in every place.
    """
    if not is_hosted() or not isinstance(texts, (list, tuple)):
        return
    longest = max((len(text) for text in texts if isinstance(text, str)), default=0)
    check_values(longest * len(texts) // 2)  # four bytes a letter


def check_text_type(dtype: Any, data: Any) -> None:
    """Refuse a list whose named text type has too much room for each entry."""
    if not is_hosted() or not isinstance(dtype, str):
        return
    found = re.search(r"[USV](\d+)", dtype)
    if found:
        texts, letters = max(_measure(data, {})[0], 1), int(found[1])
        if texts * letters // 2 > MAX_VALUES:
            refuse(
                f"'dtype' set to '{dtype}' for {texts:,} texts",
                f"{2 * MAX_VALUES // texts:,} letters for that many",
            )


__all__ = [
    "MAX_CALLS",
    "MAX_DATA_BYTES",
    "MAX_DEPTH",
    "MAX_PANELS",
    "MAX_RECIPE_BYTES",
    "MAX_VALUES",
    "check_amount",
    "check_bytes",
    "check_calls",
    "check_panels",
    "check_letters",
    "check_text_type",
    "check_unpacked",
    "check_values",
    "weight",
]

# EOF
