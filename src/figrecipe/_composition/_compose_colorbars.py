#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Carry a source panel's colorbars into the composed figure.

A colorbar is a FIGURE-level record (``FigureRecord.colorbars``), not a call on
its axes, so replaying a panel's axes calls alone dropped it: a confusion
matrix composed from its recipe lost its "Fraction" colorbar even though the
panel's own render had it. These helpers re-create each colorbar whose mappable
lives on a composed axes.

* Grid composition re-steals space from the composed axes
  (``fig.colorbar(mappable, ax=target)``) through the recording wrapper, so the
  composed recipe records it and reproduces it like any manual colorbar.
* mm composition pins the colorbar to the source's captured ``cax_bbox``,
  mapped into the panel rectangle exactly as the panel's axes are (relative to
  the source's tight ``content_bbox``), so the composed panel matches the
  standalone render. The colorbar is recorded under the composed axes key with
  its composed ``cax_bbox`` so the mm reproducer pins it identically.
"""

from typing import Any, Dict, List, Optional, Sequence, Tuple

from .._reproducer._colorbars import _STEAL_ONLY_KWARGS, COLORBAR_METHODS


def colorbars_on(source_record: Any, ax_key: str) -> List[Dict[str, Any]]:
    """Recorded colorbars whose mappable lives on source axes ``ax_key``."""
    found = []
    for info in getattr(source_record, "colorbars", None) or []:
        owner = info.get("mappable_ax_key") or info.get("ax_key")
        if owner == ax_key:
            found.append(info)
    return found


def find_mappable(ax_record: Any, result_cache: Dict[str, Any]) -> Optional[Any]:
    """The first ScalarMappable replayed from ``ax_record``'s plot calls."""
    for call in getattr(ax_record, "calls", []):
        if call.function in COLORBAR_METHODS and call.id in result_cache:
            mappable = result_cache[call.id]
            if isinstance(mappable, tuple) and call.function in ("hist2d", "specgram"):
                mappable = mappable[3]
            return mappable
    return None


def _kwargs(info: Dict[str, Any], pinned: bool) -> Dict[str, Any]:
    kw = dict(info.get("kwargs") or {})
    kw.pop("ax", None)
    kw.pop("cax", None)
    if pinned:
        kw = {k: v for k, v in kw.items() if k not in _STEAL_ONLY_KWARGS}
    return kw


def apply_presentation(cbar: Any, info: Dict[str, Any]) -> None:
    """Restore the source colorbar's ticks and outline/tick/label sizes."""
    ticks = info.get("cax_ticks")
    if ticks:
        try:
            clim_ylim = cbar.ax.get_ylim()
            cbar.set_ticks(ticks)
            cbar.ax.set_ylim(clim_ylim)
        except Exception:
            pass
    pres = info.get("cax_presentation") or {}
    if pres:
        try:
            cbar.ax.spines["outline"].set_linewidth(float(pres["outline_linewidth"]))
            cbar.ax.tick_params(
                width=float(pres["tick_width"]),
                length=float(pres["tick_length"]),
                pad=float(pres["tick_pad"]),
            )
            for label in cbar.ax.get_yticklabels():
                label.set_fontsize(float(pres["label_fontsize"]))
        except Exception:
            pass


def replay_colorbars_grid(
    fig: Any,
    target_ax: Any,
    source_record: Any,
    ax_key: str,
    ax_record: Any,
    result_cache: Dict[str, Any],
) -> None:
    """Re-create the colorbars of source axes ``ax_key`` on grid cell ``target_ax``."""
    for info in colorbars_on(source_record, ax_key):
        mappable = find_mappable(ax_record, result_cache)
        if mappable is None:
            continue
        cbar = fig.colorbar(mappable, ax=target_ax, **_kwargs(info, pinned=False))
        apply_presentation(cbar, info)


def _cax_in_panel(
    source_record: Any,
    cax_bbox: Sequence[float],
    panel: Tuple[float, float, float, float],
) -> List[float]:
    """Map a source ``cax_bbox`` into the composed panel rectangle."""
    left, bottom, width, height = panel
    cx, cy, cw, ch = cax_bbox
    from ._crop_aware import placed_bbox

    content = placed_bbox(source_record)
    if content is not None and len(content) == 4 and content[2] > 0 and content[3] > 0:
        x0, y0, w0, h0 = content
        cx, cy, cw, ch = (cx - x0) / w0, (cy - y0) / h0, cw / w0, ch / h0
    return [left + cx * width, bottom + cy * height, cw * width, ch * height]


def replay_colorbars_mm(
    mpl_fig: Any,
    fig_record: Any,
    source_record: Any,
    replayed: Sequence[Tuple[str, Any, Any, Dict[str, Any], str]],
    panel: Tuple[float, float, float, float],
) -> List[Any]:
    """Re-create a source panel's colorbars inside its mm panel rectangle.

    ``replayed`` lists ``(source_ax_key, mpl_ax, ax_record, result_cache,
    composed_ax_key)`` for every axes the panel contributed. Returns the created
    colorbar axes.
    """
    caxes = []
    for src_key, mpl_ax, ax_record, cache, composed_key in replayed:
        for info in colorbars_on(source_record, src_key):
            mappable = find_mappable(ax_record, cache)
            if mappable is None:
                continue
            cax_bbox = info.get("cax_bbox")
            if cax_bbox is not None and len(cax_bbox) == 4:
                rect = _cax_in_panel(source_record, cax_bbox, panel)
                cax = mpl_fig.add_axes(rect)
                cbar = mpl_fig.colorbar(mappable, cax=cax, **_kwargs(info, True))
                cax.set_position(rect)
            else:
                # Legacy recipe without captured geometry: steal from the axes.
                cbar = mpl_fig.colorbar(mappable, ax=mpl_ax, **_kwargs(info, False))
            apply_presentation(cbar, info)
            caxes.append(cbar.ax)
            entry = {
                "ax_key": composed_key,
                "ax_keys": [composed_key],
                "mappable_ax_key": composed_key,
                "kwargs": _kwargs(info, False),
            }
            for field in ("cax_ticks", "cax_presentation"):
                if info.get(field) is not None:
                    entry[field] = info[field]
            pos = cbar.ax.get_position()
            entry["cax_bbox"] = [pos.x0, pos.y0, pos.width, pos.height]
            fig_record.colorbars.append(entry)
            fig_record.live_colorbars.append(cbar)
    return caxes


def replay_mm_composed_colorbars(fig: Any, record: Any, axes_by_key, caches) -> None:
    """Reproducer side: pin each recorded colorbar of an mm-composed recipe."""
    for info in getattr(record, "colorbars", None) or []:
        key = info.get("mappable_ax_key") or info.get("ax_key")
        ax = axes_by_key.get(key)
        ax_record = record.axes.get(key)
        cax_bbox = info.get("cax_bbox")
        if ax is None or ax_record is None or not cax_bbox or len(cax_bbox) != 4:
            continue
        mappable = find_mappable(ax_record, caches.get(key, {}))
        if mappable is None:
            continue
        cax = fig.add_axes(cax_bbox)
        cbar = fig.colorbar(mappable, cax=cax, **_kwargs(info, True))
        cax.set_position(cax_bbox)
        apply_presentation(cbar, info)


__all__ = [
    "colorbars_on",
    "replay_colorbars_grid",
    "replay_colorbars_mm",
    "replay_mm_composed_colorbars",
]

# EOF
