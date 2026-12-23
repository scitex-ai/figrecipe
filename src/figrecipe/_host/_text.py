#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How long a text in a figure is in a host, and how wide a number in it.

A format such as ``%.1f`` makes a text from a number. Its width and precision
say how long that text becomes, whatever the number is.
"""

import functools
import re
from typing import Any, Iterator, Optional

from ._hosting import HostRefusal, is_hosted

MAX_TEXT = 20_000
#: Signs one formatted number may take.
MAX_WIDTH = 100

#: ``%-10.3f`` and ``%Y``; two parts, the width and the precision.
_PERCENT = re.compile(r"%(?:\([^)]*\))?[-+ #0]*(\d*)(?:\.(\d*))?")
#: ``{:>10.3f}``: what follows the colon.
_BRACES = re.compile(r"\{[^{}:]*:([^{}]*)\}")
#: ``.2f`` alone, as in ``format(number, ".2f")``.
_SPEC = re.compile(r"(?:.?[<>=^])?[-+ ]?#?0?(\d*)[,_]?(?:\.(\d*))?[a-zA-Z%]?")


def as_number(value: Any) -> Any:
    """A text that is a number as that number, anything else as it is.

    matplotlib reads ``"12"`` as 12 in most places, so a range has to as well.
    """
    if not isinstance(value, str):
        return value
    try:
        return float(value)
    except ValueError:
        return value


def is_format(name: str) -> bool:
    """True for the name of a setting that says how a number is written."""
    return name == "autopct" or name.endswith(("fmt", "format"))


def _widths(text: str) -> Iterator[Optional[str]]:
    if "%" not in text and "{" not in text:
        found = _SPEC.fullmatch(text)
        yield from found.groups() if found else ()
        return
    for found in _PERCENT.finditer(text):
        yield from found.groups()
    for inner in _BRACES.findall(text):
        yield from re.findall(r"\d+", inner)


def check_format(path: str, text: str) -> None:
    """Refuse a format that writes a number very wide; only in a host."""
    if not is_hosted():
        return
    for width in _widths(text):
        width = (width or "").lstrip("0")
        if width and (len(width) > 6 or int(width) > MAX_WIDTH):
            raise HostRefusal(
                f"This figure has '{path}' set to '{text:.60}'. Here a number may be "
                f"written with a width and a precision from 0 to {MAX_WIDTH}. Change "
                "it in the recipe, or draw the figure on your own computer."
            )


def guard_text() -> None:
    """Hold every text of a figure to :data:`MAX_TEXT` in a host.

    Whatever makes a text, matplotlib hands it to this one method. Safe to call
    again.
    """
    from matplotlib.text import Text

    original = Text.set_text
    if getattr(original, "_figrecipe_guard", False):
        return

    @functools.wraps(original)
    def checked(self, s):
        if is_hosted():
            s = "" if s is None else str(s)
            if len(s) > MAX_TEXT:
                raise HostRefusal(
                    f"This figure has a text of {len(s):,} letters. The limit here "
                    f"is {MAX_TEXT:,}. Make it shorter, or draw the figure on your "
                    "own computer."
                )
        return original(self, s)

    checked._figrecipe_guard = True
    Text.set_text = checked


__all__ = [
    "MAX_TEXT",
    "MAX_WIDTH",
    "as_number",
    "check_format",
    "guard_text",
    "is_format",
]

# EOF
