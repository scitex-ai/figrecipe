#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Line processing for hitmap generation."""

from typing import Any, Dict

from .._colors import id_to_rgb, mpl_color_to_hex, normalize_color
from .._detect import is_boxplot_element

#: Width of a line in the map of clickable elements (points).
MIN_CLICK_WIDTH = 3.0


def process_lines(
    ax,
    ax_idx: int,
    element_id: int,
    original_props: Dict[str, Any],
    color_map: Dict[str, Any],
    ax_info: Dict[str, Any],
) -> int:
    """Process lines (traces) on an axes.

    Returns updated element_id.
    """
    ax_plot_types = ax_info.get("types", set())
    ax_call_ids = ax_info.get("call_ids", {})
    has_boxplot = "boxplot" in ax_plot_types
    has_violin = "violinplot" in ax_plot_types
    has_regular_plot = "plot" in ax_plot_types
    has_step = "step" in ax_plot_types
    has_ecdf = "ecdf" in ax_plot_types
    has_errorbar = "errorbar" in ax_plot_types
    has_stem = "stem" in ax_plot_types
    has_triplot = "triplot" in ax_plot_types

    boxplot_ids = list(ax_call_ids.get("boxplot", []))
    violin_ids = list(ax_call_ids.get("violinplot", []))
    plot_ids = list(ax_call_ids.get("plot", []))
    step_ids = list(ax_call_ids.get("step", []))
    ecdf_ids = list(ax_call_ids.get("ecdf", []))
    errorbar_ids = list(ax_call_ids.get("errorbar", []))
    stem_ids = list(ax_call_ids.get("stem", []))
    triplot_ids = list(ax_call_ids.get("triplot", []))

    boxplot_call_id = boxplot_ids[0] if boxplot_ids else None
    violin_call_id = violin_ids[0] if violin_ids else None
    errorbar_call_id = errorbar_ids[0] if errorbar_ids else None
    stem_call_id = stem_ids[0] if stem_ids else None
    regular_line_idx = 0
    step_line_idx = 0
    ecdf_line_idx = 0
    errorbar_line_idx = 0
    stem_line_idx = 0
    boxplot_line_idx = 0
    violin_line_idx = 0
    has_record = len(ax_plot_types) > 0

    for i, line in enumerate(ax.get_lines()):
        if not line.get_visible():
            continue

        orig_label = line.get_label() or ""

        if has_record:
            if (
                orig_label.startswith("_child")
                and not has_boxplot
                and not has_violin
                and not has_regular_plot
                and not has_step
                and not has_ecdf
                and not has_errorbar
                and not has_stem
                and not has_triplot
            ):
                continue

        xdata = line.get_xdata()
        if len(xdata) == 0:
            continue

        key = f"ax{ax_idx}_line{i}"
        rgb = id_to_rgb(element_id)

        original_props[key] = {
            "color": line.get_color(),
            "markerfacecolor": line.get_markerfacecolor(),
            "markeredgecolor": line.get_markeredgecolor(),
            "linewidth": line.get_linewidth(),
            "antialiased": line.get_antialiased(),
        }

        # A click is answered by the exact colour under it: a line needs pixels
        # of its own colour, not a blend with the background.
        line.set_antialiased(False)
        line.set_linewidth(max(line.get_linewidth(), MIN_CLICK_WIDTH))
        line.set_color(normalize_color(rgb))
        line.set_markerfacecolor(normalize_color(rgb))
        line.set_markeredgecolor(normalize_color(rgb))

        call_id = None
        if has_boxplot and (is_boxplot_element(line, ax) or orig_label.startswith("_")):
            elem_type = "boxplot"
            label = (
                f"{boxplot_call_id}_line{boxplot_line_idx}"
                if boxplot_call_id
                else f"boxplot_line_{boxplot_line_idx}"
            )
            call_id = boxplot_call_id
            boxplot_line_idx += 1
        elif has_violin and orig_label.startswith("_"):
            elem_type = "violin"
            label = (
                f"{violin_call_id}_line{violin_line_idx}"
                if violin_call_id
                else f"violin_line_{violin_line_idx}"
            )
            call_id = violin_call_id
            violin_line_idx += 1
        elif has_errorbar:
            elem_type = "errorbar"
            call_id = errorbar_call_id
            label = errorbar_call_id or f"errorbar_{errorbar_line_idx}"
            errorbar_line_idx += 1
        elif has_stem and orig_label.startswith("_"):
            elem_type = "stem"
            call_id = stem_call_id
            label = stem_call_id or f"stem_{stem_line_idx}"
            stem_line_idx += 1
        elif has_step and orig_label.startswith("_"):
            elem_type = "step"
            if step_line_idx < len(step_ids):
                call_id = step_ids[step_line_idx]
                label = call_id
            else:
                call_id = f"step_{ax_idx}_{step_line_idx}"
                label = call_id
            step_line_idx += 1
        elif has_ecdf and orig_label.startswith("_"):
            elem_type = "ecdf"
            if ecdf_line_idx < len(ecdf_ids):
                call_id = ecdf_ids[ecdf_line_idx]
                label = call_id
            else:
                call_id = f"ecdf_{ax_idx}_{ecdf_line_idx}"
                label = call_id
            ecdf_line_idx += 1
        elif has_triplot and orig_label.startswith("_"):
            elem_type = "triplot"
            if triplot_ids:
                call_id = triplot_ids[0]
                label = call_id
            else:
                call_id = f"triplot_{ax_idx}"
                label = call_id
        else:
            elem_type = "line"
            label = orig_label if orig_label else f"line_{i}"
            if regular_line_idx < len(plot_ids):
                call_id = plot_ids[regular_line_idx]
                label = call_id
            else:
                call_id = f"line_{ax_idx}_{regular_line_idx}"
                if orig_label.startswith("_"):
                    label = call_id
            regular_line_idx += 1

        color_map[key] = {
            "id": element_id,
            "type": elem_type,
            "label": label,
            "ax_index": ax_idx,
            "rgb": list(rgb),
            "original_color": mpl_color_to_hex(original_props[key]["color"]),
            "call_id": call_id,
        }
        element_id += 1

    return element_id


__all__ = ["process_lines"]

# EOF
