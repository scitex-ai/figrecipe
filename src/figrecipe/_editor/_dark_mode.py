#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dark-mode recoloring for editor preview rendering."""

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .._utils._axes_titles import axes_title_texts


def apply_dark_mode(fig: Figure) -> None:
    """
    Apply dark mode colors to figure.

    Parameters
    ----------
    fig : Figure
        Matplotlib figure.
    """
    # Dark theme colors
    bg_color = "#1a1a1a"
    text_color = "#e8e8e8"

    # Update rcParams for dark mode (pie charts, panel labels)
    import matplotlib as mpl

    mpl.rcParams["text.color"] = text_color
    mpl.rcParams["axes.labelcolor"] = text_color
    mpl.rcParams["xtick.color"] = text_color
    mpl.rcParams["ytick.color"] = text_color

    # Figure background
    fig.patch.set_facecolor(bg_color)

    # Figure-level text elements (suptitle, supxlabel, supylabel)
    if hasattr(fig, "_suptitle") and fig._suptitle is not None:
        fig._suptitle.set_color(text_color)
    if hasattr(fig, "_supxlabel") and fig._supxlabel is not None:
        fig._supxlabel.set_color(text_color)
    if hasattr(fig, "_supylabel") and fig._supylabel is not None:
        fig._supylabel.set_color(text_color)

    for ax in fig.get_axes():
        _apply_dark_mode_to_axes(ax, bg_color, text_color)


def _apply_dark_mode_to_axes(ax: Axes, bg_color: str, text_color: str) -> None:
    """Apply dark mode colors to a single axes."""
    # Axes background
    ax.set_facecolor(bg_color)

    # Text colors
    ax.xaxis.label.set_color(text_color)
    ax.yaxis.label.set_color(text_color)
    for title in axes_title_texts(ax):  # loc='left'/'right' titles too
        title.set_color(text_color)

    # Tick labels and tick marks
    ax.tick_params(colors=text_color, which="both")

    # Explicitly set tick label colors (for specgram and other plots)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_color(text_color)

    # Spines
    for spine in ax.spines.values():
        spine.set_color(text_color)

    # All text objects on axes (panel labels, pie labels, annotations)
    for text in ax.texts:
        text.set_color(text_color)

    # Stat annotation bracket lines (Line2D with clip_on=False)
    for line in ax.get_lines():
        # Bracket lines have clip_on=False and are typically black
        if not line.get_clip_on():
            current_color = line.get_color()
            # Only update if it's a dark color (black or near-black)
            if current_color in ["black", "k", "#000000", (0, 0, 0), (0.0, 0.0, 0.0)]:
                line.set_color(text_color)

    # Legend
    legend = ax.get_legend()
    if legend is not None:
        frame = legend.get_frame()
        frame.set_facecolor(bg_color)
        frame.set_edgecolor(text_color)
        for text in legend.get_texts():
            text.set_color(text_color)


__all__ = ["apply_dark_mode"]
# EOF
