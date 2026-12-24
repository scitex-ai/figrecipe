#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The font settings of the editor, for its preview and for ``fr.reproduce``."""

from typing import Any, Dict

from matplotlib.axes import Axes

from .._utils._axes_titles import axes_title_texts
from ._fonts import font_family_chain


def apply_font_overrides(ax: Axes, overrides: Dict[str, Any]) -> None:
    """Apply font-related overrides to axes."""
    # Font sizes (YAML: fonts_axis_label_pt, legacy: axis_font_size_pt)
    axis_fs = overrides.get("fonts_axis_label_pt", overrides.get("axis_font_size_pt"))
    if axis_fs is not None:
        ax.xaxis.label.set_fontsize(axis_fs)
        ax.yaxis.label.set_fontsize(axis_fs)

    tick_fs = overrides.get("fonts_tick_label_pt", overrides.get("tick_font_size_pt"))
    if tick_fs is not None:
        ax.tick_params(labelsize=tick_fs)

    title_fs = overrides.get("fonts_title_pt", overrides.get("title_font_size_pt"))
    # loc="left"/"right" titles are separate artists ax.title does not reach.
    titles = axes_title_texts(ax)
    if title_fs is not None:
        for title in titles:
            title.set_fontsize(title_fs)

    family = overrides.get("fonts_family", overrides.get("font_family"))
    if family is not None:
        family = font_family_chain(family)
        ax.xaxis.label.set_fontfamily(family)
        ax.yaxis.label.set_fontfamily(family)
        for title in titles:
            title.set_fontfamily(family)
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            label.set_fontfamily(family)
        legend = ax.get_legend()
        if legend is not None:
            for t in legend.get_texts():
                t.set_fontfamily(family)


__all__ = ["apply_font_overrides"]

# EOF
