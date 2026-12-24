#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The state of numpy's global random numbers, as a text a recipe can hold.

``seaborn.stripplot`` moves its points at random. Only the random numbers it
used put them at the same places when the figure is drawn again. The state from
before the call is kept, rather than a seed of our own: the figure and every
later random number of the script stay as they are without figrecipe.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
from typing import Iterator, Optional

import numpy as np

_KIND = "MT19937"
_WORDS = 624


def state_text(state: tuple) -> str:
    """``numpy.random.get_state()`` as one line of text."""
    kind, words, position, has_gauss, gauss = state
    packed = base64.b64encode(np.asarray(words, dtype="<u4").tobytes()).decode()
    return f"{kind}:{int(position)}:{int(has_gauss)}:{float(gauss)!r}:{packed}"


def parse_state(text: str) -> tuple:
    """The state that ``state_text`` wrote, or a ``ValueError``."""
    parts = str(text).split(":")
    if len(parts) != 5 or parts[0] != _KIND:
        raise ValueError("This recipe holds random numbers of an unknown kind.")
    words = np.frombuffer(base64.b64decode(parts[4], validate=True), dtype="<u4")
    if words.size != _WORDS or not 0 <= int(parts[1]) <= _WORDS:
        raise ValueError("The random numbers of this recipe are damaged.")
    return (_KIND, words, int(parts[1]), int(parts[2]), float(parts[3]))


def state_if_used(before: tuple) -> Optional[str]:
    """``before`` as text when numbers were drawn since, else ``None``."""
    now = np.random.get_state()
    if now[2:] == before[2:] and np.array_equal(now[1], before[1]):
        return None
    return state_text(before)


@contextmanager
def drawn_from(text: Optional[str]) -> Iterator[None]:
    """Draw from a recorded state, and leave the caller's numbers untouched."""
    own = np.random.get_state()
    try:
        if text is not None:
            np.random.set_state(parse_state(text))
        yield
    finally:
        np.random.set_state(own)


__all__ = ["drawn_from", "parse_state", "state_if_used", "state_text"]

# EOF
