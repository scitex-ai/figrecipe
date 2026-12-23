#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Property restoration for hitmap generation."""

from typing import Any, Dict, List

from matplotlib.collections import (
    LineCollection,
    PathCollection,
    PolyCollection,
)


def restore_axes_properties(
    axes_list: List,
    original_props: Dict[str, Any],
    include_text: bool = True,
) -> None:
    """Restore original properties to axes elements.

    Parameters
    ----------
    axes_list : list
        List of axes to restore.
    original_props : dict
        Dictionary of original properties keyed by element key.
    include_text : bool
        Whether text elements were modified.
    """
    for ax_idx, ax in enumerate(axes_list):
        # Restore lines
        for i, line in enumerate(ax.get_lines()):
            key = f"ax{ax_idx}_line{i}"
            if key in original_props:
                props = original_props[key]
                line.set_color(props["color"])
                line.set_markerfacecolor(props["markerfacecolor"])
                line.set_markeredgecolor(props["markeredgecolor"])
                line.set_linewidth(props.get("linewidth", line.get_linewidth()))
                line.set_antialiased(props.get("antialiased", True))

        # Restore collections
        for i, coll in enumerate(ax.collections):
            if isinstance(coll, PathCollection):
                key = f"ax{ax_idx}_scatter{i}"
                if key in original_props:
                    props = original_props[key]
                    coll.set_facecolors(props["facecolors"])
                    coll.set_edgecolors(props["edgecolors"])
            elif isinstance(coll, PolyCollection):
                key = f"ax{ax_idx}_fill{i}"
                if key in original_props:
                    props = original_props[key]
                    coll.set_facecolors(props["facecolors"])
                    coll.set_edgecolors(props["edgecolors"])
            elif isinstance(coll, LineCollection):
                key = f"ax{ax_idx}_linecoll{i}"
                if key in original_props:
                    props = original_props[key]
                    if len(props["colors"]) > 0:
                        coll.set_color(props["colors"])

        # Restore patches (check all key patterns used by process_patches)
        for i, patch in enumerate(ax.patches):
            for prefix in (
                "bar",
                "polygon",
                "wedge",
                "stairs",
                "boxplot_box",
                "dbox",
                "arrow_",
            ):
                key = f"ax{ax_idx}_{prefix}{i}"
                if key in original_props:
                    props = original_props[key]
                    if "facecolor" in props:
                        patch.set_facecolor(props["facecolor"])
                    if "edgecolor" in props:
                        patch.set_edgecolor(props["edgecolor"])
                    break

        # Restore text
        if include_text:
            key = f"ax{ax_idx}_title"
            if key in original_props:
                ax.title.set_color(original_props[key]["color"])

            key = f"ax{ax_idx}_xlabel"
            if key in original_props:
                ax.xaxis.label.set_color(original_props[key]["color"])

            key = f"ax{ax_idx}_ylabel"
            if key in original_props:
                ax.yaxis.label.set_color(original_props[key]["color"])

            # Restore arbitrary text elements (diagram labels)
            for t_idx, text_obj in enumerate(ax.texts):
                key = f"ax{ax_idx}_text{t_idx}"
                if key in original_props:
                    text_obj.set_color(original_props[key]["color"])

        # Restore legend
        key = f"ax{ax_idx}_legend"
        if key in original_props:
            legend = ax.get_legend()
            if legend:
                frame = legend.get_frame()
                props = original_props[key]
                frame.set_facecolor(props["facecolor"])
                frame.set_edgecolor(props["edgecolor"])

        # Restore images
        for i, img in enumerate(ax.images):
            key = f"ax{ax_idx}_image{i}"
            if key in original_props:
                img.set_data(original_props[key]["data"])

        # Restore spines
        for spine in ax.spines.values():
            spine.set_color("black")

        # Restore tick colors
        ax.tick_params(colors="black")


def restore_figure_text(
    fig,
    original_props: Dict[str, Any],
    include_text: bool = True,
) -> None:
    """Restore figure-level text properties.

    Parameters
    ----------
    fig : Figure
        The matplotlib figure.
    original_props : dict
        Dictionary of original properties.
    include_text : bool
        Whether text elements were modified.
    """
    if not include_text:
        return

    key = "fig_suptitle"
    if key in original_props and hasattr(fig, "_suptitle") and fig._suptitle:
        fig._suptitle.set_color(original_props[key]["color"])

    key = "fig_supxlabel"
    if key in original_props and hasattr(fig, "_supxlabel") and fig._supxlabel:
        fig._supxlabel.set_color(original_props[key]["color"])

    key = "fig_supylabel"
    if key in original_props and hasattr(fig, "_supylabel") and fig._supylabel:
        fig._supylabel.set_color(original_props[key]["color"])


def restore_backgrounds(fig, axes_list: List) -> None:
    """Restore background colors.

    Parameters
    ----------
    fig : Figure
        The figure.
    axes_list : list
        List of axes.
    """
    fig.patch.set_facecolor("white")
    for ax in axes_list:
        ax.set_facecolor("white")


__all__ = [
    "restore_axes_properties",
    "restore_figure_text",
    "restore_backgrounds",
]

# EOF
