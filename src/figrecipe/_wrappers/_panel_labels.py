#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Panel label utilities for multi-panel figures."""

import string
from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from matplotlib.text import Annotation

if TYPE_CHECKING:
    from ._axes import RecordingAxes


def add_panel_labels(
    all_axes: List["RecordingAxes"],
    labels: Optional[List[str]],
    loc: str,
    offset: Tuple[float, float],
    fontsize: float,
    fontweight: str,
    text_color: str,
    record_callback: Any,
    title_aware: bool = False,
    **kwargs,
) -> List[Any]:
    """Add panel labels (A, B, C, D, etc.) to axes.

    Parameters
    ----------
    all_axes : list of RecordingAxes
        Flattened list of all axes.
    labels : list of str or None
        Custom labels. If None, uses uppercase letters.
    loc : str
        Location hint: 'upper left', 'upper right', 'lower left', 'lower right'.
    offset : tuple of float
        (x, y) offset in axes coordinates.
    fontsize : float
        Font size in points.
    fontweight : str
        Font weight.
    text_color : str
        Text color.
    record_callback : callable
        Callback to record panel labels info.
    title_aware : bool
        When True (the default-offset upper-position path), each label's y is
        lifted ABOVE its axes title at draw time so the label never renders ON
        the title. The lift is evaluated lazily because ``panel_labels=True``
        adds labels BEFORE the user sets titles (via ``set_xyt``). Has no effect
        for an axes without a title (back-compat). When False (an explicit
        user offset) the offset is honored verbatim.
    **kwargs
        Additional arguments passed to ax.text().

    Returns
    -------
    list of Text
        The matplotlib Text objects created.
    """
    n_axes = len(all_axes)

    # Generate default labels if not provided
    if labels is None:
        labels = list(string.ascii_uppercase[:n_axes])
    elif len(labels) < n_axes:
        # Extend with letters if not enough labels provided
        labels = list(labels) + list(string.ascii_uppercase[len(labels) : n_axes])

    # Calculate position based on loc
    x, y, ha, va = _calculate_position(loc, offset)

    # Record panel labels
    record_callback(
        {
            "labels": labels[:n_axes],
            "loc": loc,
            "offset": offset,
            "fontsize": fontsize,
            "fontweight": fontweight,
            "color": text_color,
            "kwargs": kwargs,
        }
    )

    # Add labels to each axes
    text_objects = []
    for ax, label in zip(all_axes, labels[:n_axes]):
        properties = dict(
            fontsize=fontsize,
            fontweight=fontweight,
            color=text_color,
            ha=ha,
            va=va,
            **kwargs,
        )
        if title_aware:
            fontdict = properties.pop("fontdict", None) or {}
            properties = {
                "clip_on": False,
                **fontdict,
                **properties,
                "transform": ax.ax.transAxes,
            }
            text = _TitleAwarePanelLabel(
                label,
                (x, y),
                xycoords=ax.ax.transAxes,
                annotation_clip=False,
                **properties,
            )
            ax.ax.add_artist(text)
        else:
            text = ax.ax.text(x, y, label, transform=ax.ax.transAxes, **properties)
        text_objects.append(text)

    return text_objects


class _TitleAwarePanelLabel(Annotation):
    """Measure title clearance in the renderer used for layout and export."""

    def update_positions(self, renderer):
        super().update_positions(renderer)
        base_y = self.xy[1]
        # A position set by the caller or the editor takes precedence over
        # automatic placement. Updating x alone still allows title clearance.
        if self.get_position()[1] != getattr(self, "_last_auto_y", base_y):
            return

        ax = self.axes
        bbox = ax.get_window_extent(renderer)
        y = base_y
        if ax.get_title() and bbox.height > 0:
            title_top = ax.title.get_window_extent(renderer).y1
            y = max(base_y, (title_top - bbox.y0) / bbox.height + 0.02)
        self.set_y(y)
        self._last_auto_y = y


def finalize_panel_labels(mpl_fig: Any) -> None:
    """Prepare the canvas and update decoration-aware composition labels."""
    mpl_fig.canvas.draw()

    from .._composition._panel_labels import layout_compose_panel_labels

    layout_compose_panel_labels(mpl_fig)


def _calculate_position(
    loc: str, offset: Tuple[float, float]
) -> Tuple[float, float, str, str]:
    """Calculate text position and alignment based on location.

    Returns
    -------
    tuple
        (x, y, ha, va) where ha/va are horizontal/vertical alignment.
    """
    if loc == "upper left":
        x, y = offset
        ha, va = "right", "bottom"
    elif loc == "upper right":
        x, y = offset
        ha, va = "left", "bottom"
    elif loc == "lower left":
        x, y = offset[0], -offset[1] + 1.0
        ha, va = "right", "top"
    elif loc == "lower right":
        x, y = offset
        ha, va = "left", "top"
    else:
        x, y = offset
        ha, va = "right", "bottom"

    return x, y, ha, va


__all__ = [
    "add_panel_labels",
    "panel_label",
    "finalize_panel_labels",
]


def panel_label(
    ax: Any,
    label: str,
    loc: str = "upper left",
    offset: Tuple[float, float] = (-0.1, 1.05),
    fontsize: float = 10,
    fontweight: str = "bold",
    text_color: str = "black",
    **kwargs,
) -> Any:
    """Place a single panel label (A, B, C, etc.) on one axes.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        The axes to annotate.
    label : str
        The panel label text (e.g. 'A', 'B', '(1)').
    loc : str
        Location hint: 'upper left' (default), 'upper right',
        'lower left', 'lower right'.
    offset : tuple of float
        (x, y) offset in axes coordinates. Default (-0.1, 1.05).
    fontsize : float
        Font size in points (default 10).
    fontweight : str
        Font weight (default 'bold').
    text_color : str
        Text color (default 'black').
    **kwargs
        Additional arguments passed to ``ax.text()``.

    Returns
    -------
    matplotlib.text.Text
        The created text annotation.
    """
    x, y, ha, va = _calculate_position(loc, offset)
    return ax.ax.text(
        x,
        y,
        label,
        transform=ax.ax.transAxes,
        fontsize=fontsize,
        fontweight=fontweight,
        color=text_color,
        ha=ha,
        va=va,
        **kwargs,
    )


# EOF
