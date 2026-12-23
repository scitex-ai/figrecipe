#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How large a picture a host draws.

A drawing needs memory for every pixel, and in a host that memory is shared by
everyone. The limits here hold inside a host only; a researcher's own machine
draws whatever fits in it.
"""

import functools
import math

from ._hosting import HostRefusal, is_hosted
from ._text import guard_text

#: One matplotlib drawing (4 bytes a pixel).
MAX_DRAWN_PIXELS = 75_000_000
#: One composed canvas (about 11 bytes a pixel while it is put together).
MAX_COMPOSED_PIXELS = 40_000_000


def check_pixels(width: float, height: float, limit: int = MAX_DRAWN_PIXELS) -> None:
    """Refuse a picture above ``limit``; a no-op outside a host."""
    if not is_hosted():
        return
    width, height = max(width, 0), max(height, 0)
    if math.isfinite(width * height) and width * height <= limit:
        return
    raise HostRefusal(
        f"This picture would have {width:.0f} x {height:.0f} pixels. The limit "
        f"here is {limit // 1_000_000} million pixels. Make the figure smaller, "
        "or use a lower resolution."
    )


def fitting_dpi(figsize, dpi: float) -> float:
    """``dpi``, lowered in a host until a figure of ``figsize`` inches fits."""
    if not is_hosted():
        return dpi
    area = float(figsize[0]) * float(figsize[1])
    if not area > 0:
        return dpi
    return min(dpi, math.sqrt(MAX_DRAWN_PIXELS / area) * 0.99)


def guard_canvas() -> None:
    """Apply :func:`check_pixels` where matplotlib takes memory for a drawing.

    Every raster drawing goes through this one class: a preview, a download, a
    measurement of text, a crop that grows to hold a distant label. Texts are
    held to their length on the way (:func:`guard_text`). Safe to call again.
    """
    from matplotlib.backends.backend_agg import RendererAgg

    guard_text()
    original = RendererAgg.__init__
    if getattr(original, "_figrecipe_guard", False):
        return

    @functools.wraps(original)
    def checked(self, width, height, *args, **kwargs):
        check_pixels(width, height)
        original(self, width, height, *args, **kwargs)

    checked._figrecipe_guard = True
    RendererAgg.__init__ = checked


__all__ = [
    "MAX_COMPOSED_PIXELS",
    "MAX_DRAWN_PIXELS",
    "check_pixels",
    "fitting_dpi",
    "guard_canvas",
]

# EOF
