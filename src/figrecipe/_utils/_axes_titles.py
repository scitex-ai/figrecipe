#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""All three title Text artists of a matplotlib Axes.

matplotlib keeps THREE title artists per Axes: ``ax.title`` (center),
``ax._left_title`` and ``ax._right_title``. ``ax.set_title(..., loc="left")``
writes into ``_left_title``, which ``ax.title`` does not reach. Styling only
``ax.title`` therefore leaves a left/right title in the font it was created
with -- for Japanese text, a face without CJK glyphs, i.e. tofu boxes.
"""

from typing import List

from matplotlib.text import Text

__all__ = ["axes_title_texts"]


def axes_title_texts(ax) -> List[Text]:
    """Return the center, left and right title artists of *ax* (deduplicated)."""
    texts: List[Text] = []
    for name in ("title", "_left_title", "_right_title"):
        text = getattr(ax, name, None)
        if isinstance(text, Text) and all(text is not t for t in texts):
            texts.append(text)
    return texts
