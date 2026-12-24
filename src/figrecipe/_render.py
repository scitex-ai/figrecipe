#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render figrecipe spec dicts to image bytes.

This module wraps figrecipe's ``create_figure_from_spec`` with style loading,
tick finalization, and byte serialization — the complete render pipeline.

Usage
-----
>>> from figrecipe import render_spec_to_bytes
>>> png = render_spec_to_bytes(spec)
>>> with open("figure.png", "wb") as f:
...     f.write(png)
"""

import io
from typing import Literal, Optional

__all__ = ["render_spec_to_bytes"]


def render_spec_to_bytes(
    spec: dict,
    *,
    dpi: int = 300,
    fmt: Literal["png", "pdf", "svg"] = "png",
    facecolor: str = "white",
    axes_mm: Optional[list] = None,
) -> bytes:
    """Render a figrecipe spec dict to image bytes.

    Parameters
    ----------
    spec : dict
        Figrecipe-compatible spec dict (as produced by ``build_spec``).
    dpi : int
        Output resolution (default 300).
    fmt : str
        Image format: ``"png"``, ``"pdf"``, or ``"svg"`` (default ``"png"``).
    facecolor : str
        Background colour (default ``"white"``).
    axes_mm : list, optional
        Receives ``(width, height)`` in mm of each axes as drawn. The page
        around them is larger, by the names, ticks and title.

    Returns
    -------
    bytes
        Encoded image bytes.
    """
    import matplotlib.pyplot as plt

    from ._api._plot import create_figure_from_spec
    from ._api._style_manager import load_style
    from .styles._clipping import finalize_clipping
    from .styles._finalize import finalize_ticks

    load_style()

    result = create_figure_from_spec(spec)
    fig = result["figure"]

    for ax in fig.get_axes():
        finalize_ticks(ax)
        finalize_clipping(ax)

    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, dpi=dpi, facecolor=facecolor, bbox_inches="tight")
    if axes_mm is not None:
        inches = fig.get_size_inches()
        for ax in fig.get_axes():
            box = ax.get_position()
            sizes = box.width * inches[0], box.height * inches[1]
            axes_mm.append(tuple(round(float(v) * 25.4, 2) for v in sizes))
    buf.seek(0)
    image_bytes = buf.read()

    plt.close("all")

    return image_bytes


# EOF
