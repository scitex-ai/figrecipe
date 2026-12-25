#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Panel labels (A, B, C, ...) for composed figures.

A composed panel label belongs OUTSIDE its panel's decorations: left of the
y tick labels / y label and level with the top of the row's title band, at one
common height for every panel in a row. The old placement used a fixed
axes-fraction offset (``(-0.1, 1.1)`` of the axes box, or ``-0.02`` of the
canvas), which is blind to the decorations: it put a label ON a long y tick
label ("1.00") and, because an equal-aspect image shrinks its axes box, put
that panel's label far lower than its neighbours'.

Placement is therefore measured from the rendered panel, not guessed:

1. Every panel is a group of axes (its plot axes plus any colorbar drawn from
   them). Its extent is the union of their tight bounding boxes -- ticks,
   tick labels, axis labels, titles, legends, colorbar labels.
2. A row's top is the highest panel top in that row.
3. Each label sits just left of its panel's extent with its top on the row
   top (``ha="right"``, ``va="top"``). If any label in a row would touch another
   panel or label (e.g. a gap narrower than the letter), the WHOLE row instead
   puts its labels above the row, left-aligned with each panel's extent, so
   the row still shares one baseline.

Labels are children of their panel's first axes, so ``constrained_layout``
(grid composition) reserves room for them, and they are re-measured at save
time (``finalize_panel_labels``), so later edits cannot leave a stale label.
The placement is recorded on ``FigureRecord.panel_labels`` (``mode="compose"``)
and re-run by the reproducer, so a reproduced figure places them identically.
"""

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from .._wrappers import RecordingAxes

_COMPOSE_TAG = "_figrecipe_compose_panel"
_PAD_FRACTION = 0.3  # gap between label and panel, as a fraction of the font size
_MAX_PASSES = 5  # layout passes; a constrained_layout figure converges in 2-3


def _panel_label_fontsize() -> float:
    """Resolve the panel-label font size from the active SCITEX_STYLE.

    Default: 10pt bold (Nature-style panel labels).  Reads ``fonts.panel_label_pt``
    from SCITEX_STYLE if set; otherwise falls back to 10pt.  ``title_pt`` is
    *not* used as a fallback because panel labels (A, B, C, ...) follow a
    different convention than axis titles.
    """
    try:
        from ..presets._scitex_style import SCITEX_STYLE

        if isinstance(SCITEX_STYLE, dict):
            fonts = SCITEX_STYLE.get("fonts") or {}
            if "panel_label_pt" in fonts:
                return float(fonts["panel_label_pt"])
    except Exception:
        pass
    return 10.0


def _get_panel_labels(numbers: Sequence[int], style: str) -> List[str]:
    """The labels for panel numbers (0 is A), in the asked style."""
    if style == "uppercase":
        return [chr(ord("A") + i) for i in numbers]
    elif style == "lowercase":
        return [chr(ord("a") + i) for i in numbers]
    else:
        return [str(i + 1) for i in numbers]


def _get_axes_at(
    axes: Any,
    row: int,
    col: int,
    nrows: int,
    ncols: int,
) -> RecordingAxes:
    """Get axes at position, handling different array shapes."""
    if nrows == 1 and ncols == 1:
        return axes
    elif nrows == 1:
        return axes[col]
    elif ncols == 1:
        return axes[row]
    else:
        return axes[row, col]


def _raw(ax: Any) -> Any:
    return ax._ax if hasattr(ax, "_ax") else ax


def add_compose_panel_labels(
    mpl_fig: Any,
    panels: Sequence[Dict[str, Any]],
    labels: Sequence[str],
    fontsize: Optional[float] = None,
    fontweight: str = "bold",
) -> List[Any]:
    """Add one label per panel and place it clear of every decoration.

    Parameters
    ----------
    mpl_fig : matplotlib.figure.Figure
        The composed figure.
    panels : sequence of dict
        One entry per panel, in label order: ``{"axes": [ax, ...], "row": key}``.
        ``axes`` are the panel's plot axes (colorbars drawn from them are found
        automatically); ``row`` is any hashable naming the panel's row.
    labels : sequence of str
        The label text per panel.
    fontsize, fontweight
        Label font; ``fontsize=None`` uses the style's ``panel_label_pt``.

    Returns
    -------
    list of matplotlib.text.Text
    """
    fs = float(fontsize) if fontsize is not None else _panel_label_fontsize()
    texts = []
    for panel, label in zip(panels, labels):
        axes = [_raw(a) for a in panel["axes"] if a is not None]
        if not axes:
            continue
        text = axes[0].text(
            0.0,
            1.0,
            label,
            transform=axes[0].transAxes,
            fontsize=fs,
            fontweight=fontweight,
            ha="right",
            va="top",
            clip_on=False,
        )
        setattr(text, _COMPOSE_TAG, {"axes": axes, "row": panel.get("row")})
        texts.append(text)
    layout_compose_panel_labels(mpl_fig)
    return texts


def _compose_labels(mpl_fig: Any) -> List[Any]:
    found = []
    for ax in mpl_fig.get_axes():
        for text in ax.texts:
            if getattr(text, _COMPOSE_TAG, None) is not None:
                found.append(text)
    return found


def _panel_axes(axes: Sequence[Any]) -> List[Any]:
    """A panel's axes plus the colorbar axes drawn from its mappables."""
    out = list(axes)
    for ax in axes:
        for mappable in [*ax.images, *ax.collections]:
            cbar = getattr(mappable, "colorbar", None)
            cax = getattr(cbar, "ax", None)
            if cax is not None and cax not in out:
                out.append(cax)
    return out


def _panel_extent(axes: Sequence[Any], renderer: Any):
    """Union of the tight bboxes (display px) of a panel's visible axes."""
    from matplotlib.transforms import Bbox

    boxes = []
    for ax in _panel_axes(axes):
        if not ax.get_visible():
            continue
        bb = ax.get_tightbbox(renderer)
        if bb is not None and np.all(np.isfinite(bb.get_points())):
            if bb.width > 0 and bb.height > 0:
                boxes.append(bb)
    return Bbox.union(boxes) if boxes else None


def _overlaps(a, b) -> bool:
    return a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1


def _anchor_transform(text: Any, dx_px: float, dy_px: float):
    """Anchor axes' top-left corner shifted by (dx, dy) display pixels.

    Anchoring to the axes (not the figure) keeps the label moving WITH its
    panel while a layout engine re-solves, so ``constrained_layout`` reserves
    room for it instead of chasing a label pinned to a fixed figure point.
    """
    from matplotlib.transforms import ScaledTranslation

    fig = text.figure
    anchor = getattr(text, _COMPOSE_TAG)["axes"][0]
    return anchor.transAxes + ScaledTranslation(
        dx_px / fig.dpi, dy_px / fig.dpi, fig.dpi_scale_trans
    )


def _place(text: Any, x_px: float, y_px: float, ha: str, va: str, renderer) -> None:
    anchor = getattr(text, _COMPOSE_TAG)["axes"][0]
    box = anchor.get_window_extent(renderer)
    offset = (float(x_px - box.x0), float(y_px - box.y1))
    getattr(text, _COMPOSE_TAG)["offset"] = offset
    text.set_ha(ha)
    text.set_va(va)
    text.set_position((0.0, 1.0))
    text.set_transform(_anchor_transform(text, *offset))


def _one_pass(mpl_fig: Any, labels: List[Any], renderer: Any) -> float:
    """Measure panels, move labels; return the largest label move in px."""
    old = [t.get_window_extent(renderer) for t in labels]
    # Measure WITHOUT the labels: they are axes children, so a visible label
    # would count as part of its own panel's decorations.
    for t in labels:
        t.set_visible(False)
    try:
        extents = [
            _panel_extent(getattr(t, _COMPOSE_TAG)["axes"], renderer) for t in labels
        ]
    finally:
        for t in labels:
            t.set_visible(True)

    rows: Dict[Any, List[int]] = {}
    for i, (t, ext) in enumerate(zip(labels, extents)):
        if ext is not None:
            rows.setdefault(getattr(t, _COMPOSE_TAG)["row"], []).append(i)

    pad = _PAD_FRACTION * labels[0].get_fontsize() * mpl_fig.dpi / 72.0
    # Side placement for every row first, then demote colliding rows.
    row_top = {r: max(extents[i].y1 for i in idx) for r, idx in rows.items()}
    for r, idx in rows.items():
        for i in idx:
            _place(labels[i], extents[i].x0 - pad, row_top[r], "right", "top", renderer)

    placed = [i for idx in rows.values() for i in idx]
    boxes = {i: labels[i].get_window_extent(renderer) for i in placed}
    for r, idx in rows.items():
        collides = False
        for i in idx:
            others = [extents[j] for j in placed if j != i]
            others += [boxes[j] for j in placed if j != i]
            if any(_overlaps(boxes[i], o) for o in others):
                collides = True
                break
        if collides:
            for i in idx:
                _place(
                    labels[i],
                    extents[i].x0,
                    row_top[r] + pad,
                    "left",
                    "bottom",
                    renderer,
                )

    new = [t.get_window_extent(renderer) for t in labels]
    return max(
        (max(abs(a.x0 - b.x0), abs(a.y0 - b.y0)) for a, b in zip(old, new)),
        default=0.0,
    )


def layout_compose_panel_labels(mpl_fig: Any) -> None:
    """(Re)place every compose panel label of ``mpl_fig``; no-op without any.

    Each pass draws the figure (so a layout engine settles the axes with the
    labels' current room reserved), then re-measures and moves the labels.
    Repeated until labels move by less than half a pixel.
    """
    labels = _compose_labels(mpl_fig)
    if not labels:
        return
    for _ in range(_MAX_PASSES):
        mpl_fig.canvas.draw()
        renderer = mpl_fig.canvas.get_renderer()
        if _one_pass(mpl_fig, labels, renderer) < 0.5:
            break


def record_compose_panel_labels(
    fig_record: Any,
    labels: Sequence[str],
    ax_keys: Sequence[Sequence[str]],
    rows: Sequence[Any],
    fontsize: Optional[float] = None,
) -> None:
    """Store the compose label spec so the reproducer re-runs the placement."""
    fig_record.panel_labels = {
        "mode": "compose",
        "labels": list(labels),
        "panels": [
            {"ax_keys": list(keys), "row": row} for keys, row in zip(ax_keys, rows)
        ],
        "fontsize": float(fontsize)
        if fontsize is not None
        else _panel_label_fontsize(),
        "fontweight": "bold",
    }


def replay_compose_panel_labels(
    mpl_fig: Any, spec: Dict[str, Any], axes_by_key
) -> None:
    """Reproduce compose labels from a recorded ``mode="compose"`` spec."""
    panels = []
    for p in spec.get("panels", []):
        axes = [axes_by_key[k] for k in p.get("ax_keys", []) if k in axes_by_key]
        panels.append({"axes": axes, "row": p.get("row")})
    add_compose_panel_labels(
        mpl_fig,
        panels,
        spec.get("labels", []),
        fontsize=spec.get("fontsize"),
        fontweight=spec.get("fontweight", "bold"),
    )


def _add_panel_labels_grid(
    axes, nrows: int, ncols: int, cells, style: str, fig_record=None
):
    """Label each filled grid cell; labels in a grid row share a height.

    ``cells`` are the (row, col) that hold a panel, in reading order.
    """
    if not cells:
        return
    labels = _get_panel_labels(range(len(cells)), style)
    panels, keys, rows = [], [], []
    for row, col in cells:
        ax = _get_axes_at(axes, row, col, nrows, ncols)
        panels.append({"axes": [ax], "row": row})
        keys.append([f"r{row}c{col}"])
        rows.append(row)
    mpl_fig = _raw(panels[0]["axes"][0]).figure
    add_compose_panel_labels(mpl_fig, panels, labels)
    if fig_record is not None:
        record_compose_panel_labels(fig_record, labels, keys, rows)


def _add_panel_labels_mm(
    mpl_fig, panel_groups, numbers, style: str, fig_record=None
) -> None:
    """Label each mm-placed source panel (all axes it contributed).

    ``panel_groups`` is a list of ``{"axes": [...], "ax_keys": [...], "row": top_mm}``;
    ``numbers`` say which letter each gets (0 is A).
    """
    labels = _get_panel_labels(numbers, style)
    add_compose_panel_labels(mpl_fig, panel_groups, labels)
    if fig_record is not None:
        record_compose_panel_labels(
            fig_record,
            labels,
            [g["ax_keys"] for g in panel_groups],
            [g["row"] for g in panel_groups],
        )


__all__ = [
    "_add_panel_labels_grid",
    "_add_panel_labels_mm",
    "add_compose_panel_labels",
    "layout_compose_panel_labels",
    "replay_compose_panel_labels",
]

# EOF
