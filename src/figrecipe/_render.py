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
from contextlib import ExitStack
from typing import Literal, Optional

__all__ = ["render_spec_to_bytes"]


#: White rim of a page of a given size, and the least that is left for all axes.
_RIM_MM = 1.0
_LEAST_AXES_MM = 5.0


def _fit_page(draw, spec: dict, dpi: int) -> tuple:
    """The figure, and the part of it that has the size asked for.

    What stands around the axes does not depend on their size, but for the
    ticks. So the axes are drawn again, smaller by what stuck out.
    """
    from matplotlib.transforms import Bbox

    config = dict(spec.get("figure") or {})
    asked = {k: config[k] for k in ("width_mm", "height_mm") if k in config}
    if not asked:
        return draw(spec), "tight"
    for _ in range(5):
        fig = draw({**spec, "figure": config})
        mpl_fig = getattr(fig, "_fig", fig)
        mpl_fig.canvas.draw()
        ink = mpl_fig.get_tightbbox(mpl_fig.canvas.get_renderer())
        taken = {"width_mm": ink.width * 25.4, "height_mm": ink.height * 25.4}
        over = {k: taken[k] + 2 * _RIM_MM - size for k, size in asked.items()}
        if max(over.values()) <= 0.1:
            break
        for key, more in over.items():
            config[key] -= max(more, 0.0)
            if config[key] < _LEAST_AXES_MM:
                raise ValueError(
                    f"figure.{key} = {asked[key]:g} leaves no room for the axes "
                    f"beside their names and ticks. Ask for a larger size."
                )
    else:
        raise ValueError("The names and ticks do not fit into the size asked for.")
    width = asked.get("width_mm", taken["width_mm"] + 2 * _RIM_MM) / 25.4
    height = asked.get("height_mm", taken["height_mm"] + 2 * _RIM_MM) / 25.4
    # matplotlib cuts a part of a pixel off, so ask for whole ones.
    width, height = ((round(v * dpi) + 0.01) / dpi for v in (width, height))
    x, y = (ink.x0 + ink.x1 - width) / 2, (ink.y0 + ink.y1 - height) / 2
    return fig, Bbox.from_bounds(x, y, width, height)


def render_spec_to_bytes(
    spec: dict,
    *,
    dpi: int = 300,
    fmt: Literal["png", "pdf", "svg"] = "png",
    facecolor: str = "white",
    axes_mm: Optional[list] = None,
    whole_page: bool = False,
) -> bytes:
    """Render a figrecipe spec dict to image bytes, leaving existing figures open.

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
    whole_page : bool
        ``figure.width_mm`` and ``height_mm`` are the size of the image. The axes
        get what the names, ticks, title and caption leave. Nothing is scaled:
        texts and lines keep their size. By default they are the size of the axes.

    Returns
    -------
    bytes
        Encoded image bytes.
    """
    from ._api._plot import _close_figure, create_figure_from_spec
    from ._api._style_manager import load_style
    from .styles._clipping import finalize_clipping
    from .styles._finalize import finalize_ticks

    load_style()

    with ExitStack() as figures:

        def draw(spec):
            figures.close()  # Release the previous page-fit attempt before drawing.
            fig = create_figure_from_spec(spec)["figure"]
            figures.callback(_close_figure, fig)
            for ax in fig.get_axes():
                finalize_ticks(ax)
                finalize_clipping(ax)
            return fig

        fig, bbox = _fit_page(draw, spec, dpi) if whole_page else (draw(spec), "tight")

        buf = io.BytesIO()
        fig.savefig(buf, format=fmt, dpi=dpi, facecolor=facecolor, bbox_inches=bbox)
        if axes_mm is not None:
            inches = fig.get_size_inches()
            for ax in fig.get_axes():
                box = ax.get_position()
                sizes = box.width * inches[0], box.height * inches[1]
                axes_mm.append(tuple(round(float(v) * 25.4, 2) for v in sizes))
        return buf.getvalue()


# EOF
