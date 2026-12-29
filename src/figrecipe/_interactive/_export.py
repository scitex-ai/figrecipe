"""Save a figure as one self-contained, interactive HTML page.

The figure is drawn by matplotlib (inline SVG, text kept as text). Line and
observation data, and tables that map each axis between data and position, are
embedded for the overlay script in
:mod:`._overlay_js` (hover read-out, drag-to-zoom, double-click reset).

No network access and no third-party JavaScript: the page opens from a file.
"""

from __future__ import annotations

import io
import json
import re
from html import escape
from pathlib import Path
from typing import Optional, Union

import matplotlib
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex
from matplotlib.container import BarContainer, ErrorbarContainer

from .._host._project_files import replace_file
from ._overlay_js import OVERLAY_JS

AXES_GID = "fr-ax-{}"
N_TABLE = 401  # samples per axis table (data <-> position)
MAX_POINTS = 4000  # per line, after thinning

FORMATS = ("number", "date", "ja_man")


def _thin(x: np.ndarray, y: np.ndarray, max_points: int = MAX_POINTS):
    """Fewer points for long lines; keep both sides of every jump so steps stay sharp."""
    n = len(x)
    if n <= max_points:
        return x, y
    dy = np.abs(np.diff(y))
    usual = np.median(dy) if len(dy) else 0.0
    keep = np.zeros(n, dtype=bool)
    keep[:: n // max_points + 1] = True
    keep[[0, -1]] = True
    jumps = np.nonzero(dy > usual * 3 + 1e-12)[0]
    keep[jumps] = True
    keep[jumps + 1] = True
    return x[keep], y[keep]


def _axis_table(ax, which: str) -> list:
    """[[fraction, data], ...] for the x or y axis, sampled evenly in position."""
    f = np.linspace(0.0, 1.0, N_TABLE)
    pts = np.column_stack([f, np.zeros_like(f)] if which == "x" else [np.zeros_like(f), f])
    data = ax.transData.inverted().transform(ax.transAxes.transform(pts))
    col = data[:, 0] if which == "x" else data[:, 1]
    return [[round(float(a), 6), float(b)] for a, b in zip(f, col)]


def _drawn_at(ax, x: np.ndarray, y: np.ndarray) -> dict:
    """Where the points stand in the axes (0 to 1), if an axis is not linear.

    Between two points matplotlib draws a straight line in position, not in value.
    A point such an axis cannot show has no position (null in the page).
    """
    if ax.transScale.is_affine:
        return {}
    to_axes = ax.transData - ax.transAxes
    with np.errstate(all="ignore"):
        at = to_axes.transform(np.column_stack([x, y]))
    return {
        name: [round(float(v), 6) if np.isfinite(v) else None for v in col]
        for name, col in zip(("px", "py"), at.T)
    }


def _lines(ax) -> list:
    out = []
    for k, ln in enumerate(ax.get_lines()):
        if ln.get_transform() != ax.transData:
            continue  # axhline, axvline: one of their coordinates is no value
        # As drawn: dates and names are numbers here.
        x = np.asarray(ln.get_xdata(orig=False), dtype=float)
        y = np.asarray(ln.get_ydata(orig=False), dtype=float)
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = x[ok], y[ok]
        if len(x) < 2 or not ln.get_visible():
            continue  # nothing to read between points
        order = np.argsort(x, kind="stable")
        x, y = _thin(x[order], y[order])
        ls = ln.get_linestyle()
        out.append({
            "x": [float(v) for v in x],
            "y": [float(v) for v in y],
            "c": to_hex(ln.get_color()),
            "w": float(ln.get_linewidth()),
            "dash": ls not in ("-", "solid", "None", "none", ""),
            "label": _label(ln),
            **_drawn_at(ax, x, y),
        })
    return out


def _label(artist):
    label = artist.get_label()
    return label if label and not label.startswith("_") else ""


def _point_rows(points):
    values = np.ma.asarray(points, dtype=float).filled(np.nan)
    return values[np.isfinite(values).all(axis=1)].tolist()


def _observations(ax) -> list:
    """Read discrete, visible artists in their drawn data coordinates."""
    series = []
    for artist in ax.collections:
        if (
            isinstance(artist, PathCollection)
            and artist.get_visible()
            and artist.get_offset_transform() == ax.transData
        ):
            points = _point_rows(artist.get_offsets())
            series.append({"label": _label(artist), "points": points, "bars": False})

    for container in ax.containers:
        if isinstance(container, BarContainer):
            bars = []
            for patch in container.patches:
                if not patch.get_visible() or patch.get_data_transform() != ax.transData:
                    continue
                x0, y0 = patch.get_xy()
                x1, y1 = x0 + patch.get_width(), y0 + patch.get_height()
                tip = ((x0 + x1) / 2, y1)
                if container.orientation == "horizontal":
                    tip = (x1, (y0 + y1) / 2)
                row = (*tip, x0, x1, y0, y1)
                if np.isfinite(row).all():
                    bars.append([float(value) for value in row])
            series.append({"label": _label(container), "points": bars, "bars": True})
        elif isinstance(container, ErrorbarContainer):
            line = container.lines[0]
            if line is not None and line.get_visible() and line.get_transform() == ax.transData:
                points = _point_rows(line.get_xydata())
                series.append({"label": _label(container), "points": points, "bars": False})
    return series


def save_html(
    fig,
    path: Union[str, Path],
    *,
    title: Optional[str] = None,
    x_format: str = "number",
    y_format: str = "number",
    x_origin: Optional[str] = None,
) -> Path:
    """Write ``fig`` as an interactive HTML page and return its path.

    Parameters
    ----------
    fig : figrecipe or matplotlib figure
    path : output ``.html`` file
    title : browser tab title (default: the file name)
    x_format, y_format : how the hover box and the zoomed axes show values:
        ``"number"``, ``"date"`` (x = days since ``x_origin``) or ``"ja_man"`` (万 units)
    x_origin : ``"YYYY-MM-DD"``, required with ``x_format="date"``
    """
    for name, v in (("x_format", x_format), ("y_format", y_format)):
        if v not in FORMATS:
            raise ValueError(f"{name} must be one of {FORMATS}, not {v!r}")
    if x_format == "date" and not x_origin:
        raise ValueError('x_format="date" needs x_origin="YYYY-MM-DD"')
    mfig = getattr(fig, "fig", fig)
    path = Path(path)
    mpl_axes = mfig.get_axes()
    gids = [ax.patch.get_gid() for ax in mpl_axes]
    buf = io.StringIO()
    try:
        for i, ax in enumerate(mpl_axes):
            ax.patch.set_gid(AXES_GID.format(i))
        with matplotlib.rc_context({"svg.fonttype": "none"}):
            mfig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.05)
    finally:
        for ax, gid in zip(mpl_axes, gids):
            ax.patch.set_gid(gid)
    # Read after drawing: matplotlib settles the limits of an axis only then.
    axes = [
        {
            "id": AXES_GID.format(i),
            "xt": _axis_table(ax, "x"),
            "yt": _axis_table(ax, "y"),
            "lines": _lines(ax),
            "observations": _observations(ax),
            "xlabel": ax.get_xlabel(),
            "ylabel": ax.get_ylabel(),
            "xfmt": x_format,
            "yfmt": y_format,
            "xorigin": x_origin,
            "yorigin": None,
        }
        for i, ax in enumerate(mpl_axes)
    ]
    svg = buf.getvalue()
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r'<svg([^>]*?) width="[^"]+" height="[^"]+"', r'<svg\1 class="fr-base"', svg, count=1)
    vb = re.search(r'viewBox="([^"]+)"', svg).group(1)
    data = escape(json.dumps({"axes": axes}, separators=(",", ":"), ensure_ascii=False), quote=True)
    page = (
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(title or path.stem)}</title><style>"
        ".fr-wrap{position:relative;max-width:100%}"
        ".fr-wrap svg{display:block;width:100%;height:auto}"
        ".fr-wrap svg.fr-ov{position:absolute;left:0;top:0;height:100%;cursor:crosshair;"
        "font-family:Arial,Helvetica,sans-serif}"
        "</style></head><body>"
        f'<div class="fr-wrap">{svg}'
        f'<svg class="fr-ov" viewBox="{vb}" preserveAspectRatio="none" data-fr="{data}"></svg></div>'
        f"<script>{OVERLAY_JS}</script></body></html>\n"
    )
    replace_file(path, page.encode("utf-8"))
    return path


def html_fragment(path: Union[str, Path]) -> str:
    """The ``<div class="fr-wrap">…</div><script>…</script>`` part of a saved page,
    for embedding the interactive figure in another HTML page."""
    t = Path(path).read_text(encoding="utf-8")
    i = t.index('<div class="fr-wrap">')
    j = t.index("</body>")
    style = re.search(r"<style>(.*?)</style>", t, re.S).group(1)
    return f"<style>{style}</style>{t[i:j]}"
