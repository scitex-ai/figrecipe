#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Helper functions for declarative plot creation."""

from functools import partial
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

# stx_*/branding-alias method type groups (driven by FIGRECIPE_ALIAS env var)
from figrecipe._branding import BRAND_ALIAS as _BA  # noqa: E402

from ._data_resolver import resolve_data  # noqa: F401 (re-exported)
from ._decorations import (  # noqa: F401
    apply_decorations,
    apply_stat_annotations,
    apply_text_annotations,
)
from ._text_axis import TextAxis, register_x_types


def protect_plot_inputs(fig, output, save_recipe, spec_path, data_paths):
    """Reject directory destinations and paths that would overwrite plot inputs."""
    from .._host._project_files import in_project, locate
    from ._save_config import paths_overlap, resolve_save_paths
    from ._separate_legend import separate_legend_paths

    if spec_path is None and not data_paths:
        return

    resolve_output = locate if in_project() else Path
    suffixes = [suffix.lower() for suffix in output.suffixes]
    destinations = (resolve_output(output),)
    data_dir = None
    if suffixes[-2:] not in ([".fig", ".zip"], [".plt", ".zip"]):
        image, recipe, _ = resolve_save_paths(output)
        destinations = (resolve_output(image),) + tuple(
            resolve_output(path)
            for pair in separate_legend_paths(fig, image)
            for path in (pair if save_recipe else pair[:1])
        )
        if save_recipe:
            destinations += (resolve_output(recipe),)
            data_dir = resolve_output(recipe.with_name(f"{recipe.stem}_data")).resolve()

    for destination in destinations:
        if destination.is_dir():
            raise ValueError(
                f"Output '{destination}' is a directory. Choose a different --output."
            )

    if data_dir is not None:
        if any(Path(path).is_relative_to(data_dir) for path in data_paths):
            raise ValueError(
                "This output would write into a source data directory. "
                "Choose a different --output."
            )
        if data_dir.is_dir():
            destinations += tuple(data_dir.iterdir())

    if spec_path is not None and paths_overlap(destinations, (spec_path,)):
        raise ValueError(
            "This output would overwrite the input spec. Choose a different --output."
        )
    if paths_overlap(destinations, data_paths):
        raise ValueError(
            "This output would overwrite a plot data file. Choose a different --output."
        )


def _fr(*names: str) -> set:
    """Every spelling of these plot types: ``stx_*``, ``fr_*`` and the alias.

    The MCP tools always send ``fr_*``, whatever alias the umbrella package set.
    """
    return {f"{prefix}_{n}" for prefix in ("stx", "fr", _BA) for n in names}


_FR_LINE = _fr("line")
_FR_SINGLE_ARG = _fr("ecdf", "raster", "heatmap", "image", "violin")
_FR_TWO_ARG = _fr("scatter_hist")
_FR_LINE_XX = _fr("mean_std", "mean_ci", "median_iqr")
_FR_SHADED = _fr("shaded_line")
_FR_FILLV = _fr("fillv")
_FR_CONF_MAT = _fr("conf_mat")
_FR_RECTANGLE = _fr("rectangle")
_ERRORBAR_OPTIONS = {"xerr", "yerr"}

register_x_types(_FR_LINE | _FR_SHADED, "x")
register_x_types(_FR_LINE_XX, "y")

# Plot types that produce a ScalarMappable and need an auto-colorbar
_COLORBAR_TYPES = {"imshow", "matshow", "heatmap", "pcolor", "pcolormesh", "contourf"}


def apply_plots(
    ax,
    plots: List[Dict[str, Any]],
    plot_types: Dict,
    reserved_keys: set,
    *,
    data_directory: Optional[Path] = None,
) -> TextAxis:
    """Apply plot elements to an axes; return what its x values mean."""
    from ..styles._internal import resolve_colors_in_kwargs

    boxplot_reserved_keys = {"color", "colors"}
    x_axis = TextAxis(as_labels=any(p.get("type") == "bar" for p in plots))
    read_data = partial(resolve_data, data_directory=data_directory)

    for plot_spec in plots:
        plot_type = plot_spec.get("type", "line")

        if plot_type not in plot_types:
            raise ValueError(f"Unknown plot type: {plot_type}")

        trace_id = plot_spec.get("id")
        if trace_id is not None and not isinstance(trace_id, str):
            raise ValueError("Plot 'id' must be a string. Quote a numeric ID in YAML.")

        method_name = plot_types[plot_type]
        method = getattr(ax, method_name)

        data_spec = plot_spec.get("data", {})
        data_file = plot_spec.get("data_file")

        coordinates = {key: plot_spec.get(key) for key in ("x", "y", "z")}
        if isinstance(data_spec, dict):
            for key, value in coordinates.items():
                if value is None:
                    coordinates[key] = data_spec.get(key)
            data_spec = data_spec.get("dataset")

        x = read_data(coordinates["x"], data_file=data_file)
        z = read_data(coordinates["z"], data_file=data_file)
        data = read_data(data_spec, data_file=data_file)

        # Plain two-coordinate lines otherwise interpret a file-like y as a format.
        y = read_data(
            coordinates["y"],
            data_file=data_file,
            require_file=(
                x is not None
                and plot_type in ("line", "plot")
                and not _ERRORBAR_OPTIONS.intersection(plot_spec.keys() - reserved_keys)
            ),
        )

        # Shaded bounds keep their spec keys and may name CSV columns.
        bounds = {
            k: plot_spec[k]
            for k in ("y1", "y2", "y_lower", "y_middle", "y_upper")
            if k in plot_spec
        }
        for k, v in bounds.items():
            if isinstance(v, str) and data_file is not None:
                bounds[k] = read_data(v, data_file=data_file).tolist()
        resolved = {"x": x, "y": y, "xerr": plot_spec.get("xerr"), **bounds}
        x_axis.read(plot_type, coordinates, resolved)
        x, y = resolved["x"], resolved["y"]

        excluded_keys = reserved_keys.copy()
        if plot_type in ("boxplot", "box"):
            excluded_keys = excluded_keys | boxplot_reserved_keys
        plot_spec = {**plot_spec, **bounds}
        kwargs = {k: v for k, v in plot_spec.items() if k not in excluded_keys}
        kwargs = resolve_colors_in_kwargs(kwargs)

        _call_plot_method(method, plot_type, x, y, z, data, kwargs, plot_spec, ax)

    return x_axis


def _call_plot_method(method, plot_type, x, y, z, data, kwargs, plot_spec, ax=None):
    """Call the appropriate plot method based on plot type."""
    if plot_type in (
        "hist",
        "pie",
        "eventplot",
        "acorr",
        "ecdf",
        "angle_spectrum",
        "magnitude_spectrum",
        "phase_spectrum",
    ):
        if x is not None:
            method(x, **kwargs)
        elif data is not None:
            method(data, **kwargs)
    elif plot_type in ("boxplot", "box", "violinplot", "violin"):
        _apply_boxplot(method, plot_type, x, data, kwargs, plot_spec, ax)
    elif plot_type in ("imshow", "matshow", "heatmap", "spy"):
        # 2D data — check data, then z, then x (user often passes matrix as x)
        plot_data = data if data is not None else (z if z is not None else x)
        if plot_data is not None:
            result = method(plot_data, **kwargs)
            if plot_type != "spy" and ax is not None:
                _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type in ("pcolor", "pcolormesh"):
        if x is not None and y is not None and z is not None:
            result = method(x, y, z, **kwargs)
        elif z is not None:
            result = method(z, **kwargs)
        elif data is not None:
            result = method(data, **kwargs)
        else:
            result = None
        if result is not None and ax is not None:
            _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type == "contourf":
        if x is not None and y is not None and z is not None:
            result = method(x, y, z, **kwargs)
        elif z is not None:
            result = method(z, **kwargs)
        else:
            result = None
        if result is not None and ax is not None:
            _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type == "contour":
        if x is not None and y is not None and z is not None:
            result = method(x, y, z, **kwargs)
        elif z is not None:
            result = method(z, **kwargs)
        elif data is not None:
            result = method(data, **kwargs)
        else:
            result = None
        if result is not None and ax is not None:
            _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type == "specgram":
        # specgram returns (spectrum, freqs, t, im) — im is the AxesImage
        if x is not None:
            ret = method(x, **kwargs)
            if ax is not None and isinstance(ret, tuple) and len(ret) == 4:
                _maybe_add_colorbar(ret[3], ax, plot_spec)
    elif plot_type == "hexbin":
        if x is not None and y is not None:
            result = method(x, y, **kwargs)
            if ax is not None:
                _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type == "hist2d":
        if x is not None and y is not None:
            _counts, _xe, _ye, result = method(x, y, **kwargs)
            if ax is not None:
                _maybe_add_colorbar(result, ax, plot_spec)
    elif plot_type in ("xcorr", "csd", "cohere"):
        if x is not None and y is not None:
            method(x, y, **kwargs)
    elif plot_type == "stairs":
        if x is not None and y is not None:
            method(x, y, **kwargs)
        elif x is not None:
            method(x, **kwargs)
    elif plot_type == "stackplot":
        if x is not None and y is not None:
            y_arr = np.asarray(y)
            if y_arr.ndim == 1:
                method(x, y_arr, **kwargs)
            else:
                method(x, *y_arr, **kwargs)
    elif plot_type == "fill_betweenx":
        y2 = plot_spec.get("y2")
        ykw = {k: v for k, v in kwargs.items() if k != "y2"}
        if x is not None and y is not None and y2 is not None:
            method(x, y, y2, **ykw)
        elif x is not None and y is not None:
            method(x, y, **ykw)
    elif plot_type in ("quiver", "streamplot"):
        u = plot_spec.get("u")
        v = plot_spec.get("v")
        ukw = {k: v2 for k, v2 in kwargs.items() if k not in ("u", "v")}
        if x is not None and y is not None and u is not None and v is not None:
            method(x, y, u, v, **ukw)
    elif plot_type in ("bar", "barh"):
        _apply_bar(method, plot_type, x, y, kwargs, plot_spec)
    elif plot_type in ("line", "plot") and _ERRORBAR_OPTIONS.intersection(kwargs):
        # ax.plot takes no error bars; errorbar draws the same line with them.
        ax.errorbar(x, y, **kwargs)
    elif plot_type in _FR_SINGLE_ARG:
        if x is not None:
            method(x, **kwargs)
    elif plot_type in _FR_TWO_ARG:
        if x is not None and y is not None:
            method(x, y, **kwargs)
    elif plot_type in _FR_LINE_XX:
        if x is not None:
            if y is not None:
                method(x, xx=y, **kwargs)
            else:
                method(x, **kwargs)
    elif plot_type in _FR_SHADED:
        y_lower = plot_spec.get("y_lower")
        y_middle = plot_spec.get("y_middle")
        y_upper = plot_spec.get("y_upper")
        if x is not None:
            method(x, y_lower, y_middle, y_upper, **kwargs)
    elif plot_type in _FR_FILLV:
        fillv_kw = {k: v for k, v in kwargs.items() if k in ("color", "alpha", "id")}
        if x is not None and y is not None:
            method(x, y, **fillv_kw)
    elif plot_type in _FR_CONF_MAT:
        if x is not None:
            method(x, **kwargs)
    elif plot_type in _FR_RECTANGLE:
        if x is not None and y is not None:
            method(x, y, **kwargs)
    else:
        if x is not None and y is not None:
            method(x, y, **kwargs)
        elif y is not None:
            method(y, **kwargs)
        elif x is not None:
            method(x, **kwargs)


def _maybe_add_colorbar(mappable, ax, plot_spec):
    """Add a styled colorbar if the plot produced a ScalarMappable."""
    if plot_spec.get("colorbar") is False:
        return
    try:
        from .._utils._colorbar import add_colorbar
        from .._wrappers._figure_registry import get_recording_figure

        mpl_ax = ax._ax if hasattr(ax, "_ax") else ax
        fig = mpl_ax.get_figure()
        add_colorbar(get_recording_figure(fig) or fig, mappable, ax=mpl_ax)
    except Exception:
        pass  # Non-fatal: colorbar is a nicety


def _apply_bar(method, plot_type, x, y, kwargs, plot_spec):
    """Draw one bar series in one colour, or with the colours the spec lists.

    Different colours would read as different groups, so bars differ only when
    the caller says how: ``colors: [...]`` gives one colour per bar.
    """
    if plot_spec.get("colors") is not None:
        kwargs = {k: v for k, v in kwargs.items() if k not in ("color", "colors")}
        kwargs["color"] = plot_spec["colors"]
    if x is not None and y is not None:
        method(x, y, **kwargs)
    elif x is not None:
        method(x, **kwargs)


def _apply_boxplot(method, plot_type, x, data, kwargs, plot_spec, ax=None):
    """Apply boxplot or violinplot with color handling."""
    box_colors = plot_spec.get("color") or plot_spec.get("colors")

    if plot_type in ("boxplot", "box"):
        kwargs.setdefault("patch_artist", True)

    plot_data = data if data is not None else x
    # matplotlib boxplot treats columns of a 2D array as groups — convert to
    # a list of 1D arrays so each *row* (user-provided group) becomes one box.
    if (
        plot_type in ("boxplot", "box")
        and isinstance(plot_data, np.ndarray)
        and plot_data.ndim == 2
    ):
        plot_data = list(plot_data)

    if plot_data is not None:
        result = method(plot_data, **kwargs)

        if plot_type in ("boxplot", "box"):
            from ..styles._color_resolver import get_color_map, resolve_color

            boxes = result.get("boxes", [])
            if box_colors is not None:
                if isinstance(box_colors, str):
                    resolved = resolve_color(box_colors)
                    for box in boxes:
                        box.set_facecolor(resolved)
                elif isinstance(box_colors, (list, tuple)):
                    resolved_colors = [
                        resolve_color(c) if isinstance(c, str) else c
                        for c in box_colors
                    ]
                    if len(resolved_colors) != len(boxes):
                        raise ValueError(
                            f"Number of colors ({len(resolved_colors)}) must match "
                            f"number of boxes ({len(boxes)}). "
                            f"Provide exactly one color per group."
                        )
                    for box, color in zip(boxes, resolved_colors):
                        box.set_facecolor(color)
            elif boxes:
                # No colors specified — cycle through SCITEX palette
                color_map = get_color_map()
                if color_map:
                    _cycle_names = [
                        "blue",
                        "orange",
                        "green",
                        "red",
                        "purple",
                        "brown",
                        "pink",
                        "gray",
                        "yellow",
                        "navy",
                    ]
                    cycle = [color_map[n] for n in _cycle_names if n in color_map]
                    if cycle:
                        for i, box in enumerate(boxes):
                            box.set_facecolor(cycle[i % len(cycle)])

            if ax is not None:
                from ..styles._plot_styles import apply_boxplot_style
                from ..styles._style_loader import get_current_style_dict

                mpl_ax = ax._ax if hasattr(ax, "_ax") else ax
                style_dict = get_current_style_dict()
                apply_boxplot_style(mpl_ax, style_dict, result)


def clear_csv_cache() -> None:
    """Clear the CSV file cache (delegates to _data_resolver)."""
    from ._data_resolver import clear_csv_cache as _clear

    _clear()


# EOF
