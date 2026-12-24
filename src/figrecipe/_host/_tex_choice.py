#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LaTeX text on a researcher's own machine is the choice of who draws.

Your own script chooses it with ``text.usetex``. A recipe that asks for it was
often made by somebody else, on a machine with another LaTeX, so opening one
takes a word of yours::

    fr.reproduce("figure.yaml", allow_tex=True)
    with fr.allow_tex():
        fr.compose(...)

``FIGRECIPE_ALLOW_TEX=1`` says it for the command line and the editor. A figure
you save is checked with the settings it was drawn with. Inside a host there is
no LaTeX, whatever is said here (``_tex``).
"""

import os
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator

from ._hosting import HostRefusal, is_hosted

_CHOSEN: ContextVar[bool] = ContextVar("figrecipe_allow_tex", default=False)


@contextmanager
def allow_tex(allowed: bool = True) -> Iterator[None]:
    """Draw recipes that use LaTeX text with the LaTeX of this machine."""
    before = _CHOSEN.set(bool(allowed) or _CHOSEN.get())
    try:
        yield
    finally:
        _CHOSEN.reset(before)


def tex_is_chosen() -> bool:
    """True when the person who draws has asked for LaTeX text."""
    import matplotlib as mpl

    if is_hosted():
        return False
    said = os.environ.get("FIGRECIPE_ALLOW_TEX", "").strip()
    return _CHOSEN.get() or said not in ("", "0") or bool(mpl.rcParams["text.usetex"])


def _asks_for_tex(given: Any) -> bool:
    """Whether ``usetex`` is switched on anywhere in a recipe."""
    seen, todo = set(), [given]
    while todo:
        node = todo.pop()
        if hasattr(node, "__dataclass_fields__"):
            node = vars(node)
        if not isinstance(node, (dict, list, tuple)) or id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, dict):
            for key, value in node.items():
                on = value and not isinstance(value, (dict, list, tuple))
                if on and str(key).casefold().rsplit(".", 1)[-1] == "usetex":
                    return True
            todo.extend(node.values())
        elif node and not isinstance(node[0], (int, float, str)):
            todo.extend(node)
    return False


def check_recipe_tex(*given: Any) -> None:
    """Ask for the choice before a recipe with LaTeX text is drawn."""
    if is_hosted() or not any(map(_asks_for_tex, given)) or tex_is_chosen():
        return
    raise HostRefusal(
        "This recipe draws its text with LaTeX. To use the LaTeX of this "
        "computer, open it with allow_tex=True, or inside `with fr.allow_tex():` "
        "(FIGRECIPE_ALLOW_TEX=1 for the command line and the editor)."
    )


__all__ = ["allow_tex", "check_recipe_tex", "tex_is_chosen"]

# EOF
