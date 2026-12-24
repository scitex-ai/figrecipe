#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fonts are chosen by family name in a host.

matplotlib also takes a font by its file, directly (``fname``) or inside a
fontconfig pattern (``":file=..."``), in every place that names a font. All of
them end in ``FontProperties.set_file``, and :func:`guard_fonts` stands there.
:func:`names_a_file` finds the pattern beforehand, so the person gets the
message before anything is drawn.
"""

import functools
import os
import re
import stat
from typing import Any

from ._hosting import HostRefusal, is_hosted

_FONT_KEYS = ("fontproperties", "font_properties")
_FILE_PART = re.compile(r"(?:^|[^\\])(?:\\\\)*:\s*file\b", re.IGNORECASE)


def _message(name: str) -> str:
    return (
        f"This figure names a font by its file ({name}). Name the font family "
        "instead, for example 'DejaVu Sans'."
    )


def names_a_file(name: str, value: Any) -> bool:
    """True when the setting ``name`` asks for a font by its file."""
    key = name.rsplit(".", 1)[-1].casefold()
    if key == "fname":
        return bool(value)
    is_font = key in ("font", "prop", "family", "fontfamily") or key.endswith(_FONT_KEYS)
    if not is_font and "mathtext." not in name:
        return False
    return isinstance(value, str) and _FILE_PART.search(value) is not None


def refuse_font_file(name: str, value: Any) -> None:
    if names_a_file(name, value):
        raise HostRefusal(_message(f"setting '{name}'"))


def _check_file(file: Any) -> None:
    if file is None:
        return
    if is_hosted():
        from matplotlib.font_manager import fontManager

        known = {font.fname for font in fontManager.ttflist}
        if str(file) in known:
            return
        # The same file by another path: a linked folder of the installation.
        real = os.path.realpath(str(file))
        if any(os.path.realpath(name) == real for name in known):
            return
        raise HostRefusal(_message(f"'{os.path.basename(str(file))}'"))
    try:
        regular = stat.S_ISREG(os.stat(file).st_mode)
    except OSError:
        return  # matplotlib says that it is missing
    if not regular:
        raise HostRefusal(f"'{os.path.basename(str(file))}' is not a font file.")


def guard_fonts() -> None:
    """Check every font file matplotlib is given. Safe to call again."""
    from matplotlib.font_manager import FontProperties

    original = FontProperties.set_file
    if getattr(original, "_figrecipe_guard", False):
        return

    @functools.wraps(original)
    def checked(self, file):
        _check_file(file)
        return original(self, file)

    checked._figrecipe_guard = True
    FontProperties.set_file = checked


__all__ = ["guard_fonts", "names_a_file", "refuse_font_file"]

# EOF
