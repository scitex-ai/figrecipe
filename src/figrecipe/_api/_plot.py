#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Declarative figure creation from spec dictionaries.

Spec Format
-----------
figure:
  width_mm: 80           # Width of the axes in mm (with ncols: of all together)
  height_mm: 60          # Height of the axes in mm (with nrows: of all together)
  nrows: 1               # Number of subplot rows
  ncols: 1               # Number of subplot columns
  style: SCITEX          # Style preset: SCITEX or MATPLOTLIB
  facecolor: white       # Background color (default: that of the style)

plots:                   # List of plot elements (for single axes)
  - type: line           # Plot type: line, scatter, bar, hist, box, etc.
    x: [1, 2, 3]         # X data (list or reference to external file)
    y: [1, 4, 9]         # Y data
    color: blue          # Any matplotlib kwargs
    label: "my line"
    yerr: [0.1, 0.2, 0.1]  # Error bars (optional)
    capsize: 3           # Error bar cap size (optional)

  # x may also be dates or labels. Dates sit at their true time, labels at
  # 0, 1, 2, ...; the ticks show the text as written, as many as fit.
  - type: line
    x: ["2025-10", "2025-11", "2025-12"]
    y: [1.07, 1.07, 1.09]

  # CSV column support - use column names from data_file
  - type: scatter
    data_file: experiment.csv  # Path to CSV file
    x: time                    # Column name (string = column lookup)
    y: temperature             # Column name
    color: red

axes:                    # For multi-axes figures
  - row: 0
    col: 0
    plots: [...]
    xlabel: "X"
    ylabel: "Y"

stat_annotations:        # Statistical significance brackets
  - x1: 0                # Left group x position
    x2: 1                # Right group x position
    y: 5.5               # Bracket y position
    text: "***"          # Explicit text: "***", "**", "*", "n.s."
  - x1: 0
    x2: 2
    y: 6.5
    p_value: 0.02        # Auto-convert to stars (alternative to text)
    style: stars         # "stars", "p_value", "both", "bracket_only"

# Axes decorations (apply to single axes or all axes)
xlabel: "X axis"
ylabel: "Y axis"
title: "My Title"
legend: true
xlim: [0, 10]
ylim: [0, 100]

xticks:                  # Custom x-axis ticks
  positions: [0, 1, 2]   # Tick positions
  labels: ["A", "B", "C"]  # Tick labels (categorical)

yticks:                  # Custom y-axis ticks (same format)
  positions: [0, 5, 10]
  labels: ["Low", "Med", "High"]
"""

from numbers import Integral
from pathlib import Path
from typing import Any, Dict, Optional, Union

import numpy as np

# Supported plot types and their matplotlib method names
PLOT_TYPES = {
    # Line/curve
    "line": "plot",
    "plot": "plot",
    "step": "step",
    "fill": "fill",
    "fill_between": "fill_between",
    "fill_betweenx": "fill_betweenx",
    "errorbar": "errorbar",
    # Scatter/points
    "scatter": "scatter",
    # Bar/categorical
    "bar": "bar",
    "barh": "barh",
    # Distribution
    "hist": "hist",
    "hist2d": "hist2d",
    "boxplot": "boxplot",
    "box": "boxplot",
    "violinplot": "violinplot",
    "violin": "violinplot",
    # Image/matrix
    "imshow": "imshow",
    "matshow": "matshow",
    "pcolormesh": "pcolormesh",
    "contour": "contour",
    "contourf": "contourf",
    # Special
    "pie": "pie",
    "stem": "stem",
    "eventplot": "eventplot",
    "hexbin": "hexbin",
    # Spectral
    "specgram": "specgram",
    "psd": "psd",
    "csd": "csd",
    "cohere": "cohere",
    "angle_spectrum": "angle_spectrum",
    "magnitude_spectrum": "magnitude_spectrum",
    "phase_spectrum": "phase_spectrum",
    # Log-scale line plots (same convention as plot)
    "loglog": "loglog",
    "semilogx": "semilogx",
    "semilogy": "semilogy",
    # Additional 2D grid
    "pcolor": "pcolor",
    # Stacked area
    "stackplot": "stackplot",
    # Step / distribution
    "stairs": "stairs",
    "ecdf": "ecdf",
    # Matrix / sparse
    "spy": "spy",
    # Correlation
    "acorr": "acorr",
    "xcorr": "xcorr",
    # Vector fields
    "quiver": "quiver",
    "streamplot": "streamplot",
    # Heatmap (convenience alias)
    "heatmap": "imshow",
}
# SciTeX / figrecipe scientific plots — populated from branding alias
from figrecipe._branding import BRAND_ALIAS as _BRAND_ALIAS  # noqa: E402

for _s in (
    "line",
    "shaded_line",
    "mean_std",
    "mean_ci",
    "median_iqr",
    "conf_mat",
    "ecdf",
    "raster",
    "scatter_hist",
    "heatmap",
    "fillv",
    "rectangle",
    "image",
    "violin",
):
    PLOT_TYPES[f"stx_{_s}"] = f"stx_{_s}"
    PLOT_TYPES[f"fr_{_s}"] = f"fr_{_s}"  # Always register fr_ prefix
    if _BRAND_ALIAS not in ("stx", "fr"):
        PLOT_TYPES[f"{_BRAND_ALIAS}_{_s}"] = f"{_BRAND_ALIAS}_{_s}"
del _s, _BRAND_ALIAS

#: The source line, in points: that of the legend in the SCITEX style.
SOURCE_FONTSIZE = 6

# Keys handled by the spec before calling the recording axes.
RESERVED_KEYS = {
    "type",
    "x",
    "y",
    "z",
    "data",
    "data_file",
    "style",
    "u",
    "v",
    # colorbar is handled by figrecipe, not passed to matplotlib
    "colorbar",
    # stx_*/fr_* shaded_line positional args (extracted manually in dispatch)
    "y_lower",
    "y_middle",
    "y_upper",
}


def create_figure_from_spec(
    spec: Dict[str, Any],
    output_path: Optional[Union[str, Path]] = None,
    dpi: int = 300,
    save_recipe: bool = False,
    show: bool = False,
    sources=None,
    *,
    data_directory: Optional[Path] = None,
    spec_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Create a matplotlib figure from a declarative spec.

    Parameters
    ----------
    spec : dict
        Declarative specification for the figure.
    output_path : str or Path, optional
        Path to save the figure.
    dpi : int
        DPI for raster output.
    save_recipe : bool
        If True, also save as figrecipe recipe.
    show : bool
        If True, display the figure.
    sources : figrecipe._api._sources.Sources, optional
        Looked-up origins, written under the figure. Never read from *spec*:
        whoever writes the spec does not get to write the source.
    data_directory : Path, optional
        Local fallback directory when a relative data file is absent in the working directory.
    spec_path : Path, optional
        Source specification file to protect during export.

    Returns
    -------
    dict
        Result containing 'figure', 'axes', 'image_path', 'recipe_path' and
        'warnings' (see ``figrecipe._quality._figure_warnings``).
    """
    import matplotlib.pyplot as plt

    import figrecipe as fr

    from .._host._tex import check_offered
    from .._serializer._clew import collecting_inputs
    from ._plot_helpers import protect_plot_inputs

    check_offered(spec)

    # Extract figure config
    fig_config = spec.get("figure", {})
    nrows = fig_config.get("nrows", 1)
    ncols = fig_config.get("ncols", 1)
    for field, count in (("nrows", nrows), ("ncols", ncols)):
        if not isinstance(count, Integral) or isinstance(count, bool) or count < 1:
            raise ValueError(
                f"figure.{field} must be a positive integer; got {count!r}."
            )

    # Apply style if specified
    style = fig_config.get("style")
    if style:
        fr.load_style(style)

    # Create figure
    fig_kwargs = {}
    if "width_mm" in fig_config:
        fig_kwargs["axes_width_mm"] = fig_config["width_mm"] / ncols
    if "height_mm" in fig_config:
        fig_kwargs["axes_height_mm"] = fig_config["height_mm"] / nrows

    fig, axes = fr.subplots(nrows=nrows, ncols=ncols, **fig_kwargs)

    try:
        # Apply facecolor if specified (for non-transparent backgrounds)
        facecolor = fig_config.get("facecolor")
        if facecolor:
            _apply_facecolor(fig, axes, facecolor)

        # Normalize axes to 2D array for consistent indexing
        axes_array = _normalize_axes_array(axes, nrows, ncols)

        # Handle plots specification
        with collecting_inputs() as plot_inputs:
            if "plots" in spec:
                _draw_axes(axes_array[0, 0], spec, data_directory)
            elif "axes" in spec or "subplots" in spec:
                axes_specs = spec.get("axes") or spec.get("subplots", [])
                for ax_spec in axes_specs:
                    row, col = _parse_axes_position(ax_spec, nrows, ncols)
                    _draw_axes(axes_array[row, col], ax_spec, data_directory)

        # Add figure caption if specified
        caption = spec.get("caption")
        if caption:
            _add_caption(fig, caption, spec.get("caption_fontsize", 8))
        if sources is not None and sources.found:
            _add_source_line(fig, sources, caption, spec.get("caption_fontsize", 8))

        result = {
            "figure": fig,
            "axes": axes,
            "image_path": None,
            "recipe_path": None,
        }

        # Save or show
        if output_path:
            output_path = Path(output_path)
            protect_plot_inputs(fig, output_path, save_recipe, spec_path, plot_inputs)
            result = _save_figure(fig, output_path, dpi, save_recipe, facecolor, result)

        from .._quality._figure_warnings import figure_warnings

        result["warnings"] = figure_warnings(fig)

        if show:
            plt.show()
    except BaseException:
        _close_figure(fig)
        raise

    if not show and output_path:
        _close_figure(fig)
    return result


def _draw_axes(ax, spec: Dict[str, Any], data_directory: Optional[Path]) -> None:
    """Draw one axes: its plots, its decorations, then readable x ticks."""
    from ._plot_helpers import apply_decorations, apply_plots

    if "plots" not in spec:
        apply_decorations(ax, spec)
        return
    x_axis = apply_plots(
        ax, spec["plots"], PLOT_TYPES, RESERVED_KEYS, data_directory=data_directory
    )
    apply_decorations(ax, x_axis.place(spec))
    if "xticks" not in spec:
        x_axis.fit_ticks(ax)


def _apply_facecolor(fig, axes, facecolor: str) -> None:
    """Apply facecolor to figure and axes backgrounds."""
    underlying_fig = fig._fig if hasattr(fig, "_fig") else fig
    underlying_fig.patch.set_facecolor(facecolor)
    # Also set axes facecolor for consistent background
    if hasattr(axes, "__iter__"):
        for ax in np.array(axes).flat:
            underlying_ax = ax._ax if hasattr(ax, "_ax") else ax
            underlying_ax.set_facecolor(facecolor)
    else:
        underlying_ax = axes._ax if hasattr(axes, "_ax") else axes
        underlying_ax.set_facecolor(facecolor)


def _normalize_axes_array(axes, nrows: int, ncols: int) -> np.ndarray:
    """Normalize axes to 2D array for consistent indexing."""
    if nrows == 1 and ncols == 1:
        return np.array([[axes]])
    elif nrows == 1:
        return np.array([axes])
    elif ncols == 1:
        return np.array([[ax] for ax in axes])
    else:
        return axes


def _parse_axes_position(ax_spec: Dict, nrows: int, ncols: int) -> tuple[int, int]:
    """Resolve a zero-based panel position before indexing the axes array."""
    if "panel" in ax_spec:
        panel = ax_spec["panel"]
        parts = panel.split(",") if isinstance(panel, str) else []
        try:
            if len(parts) == 1:
                parts.append("0")
            row, col = map(int, parts)
        except ValueError as exc:
            raise ValueError(
                f"Invalid panel {panel!r}: panel must be a row or 'row,col' string."
            ) from exc
    else:
        row = ax_spec.get("row", 0)
        col = ax_spec.get("col", 0)
    if not all(
        isinstance(index, Integral) and not isinstance(index, bool)
        for index in (row, col)
    ):
        raise ValueError(
            f"Panel row and col must be zero-based integers; got {row!r}, {col!r}."
        )
    if not (0 <= row < nrows and 0 <= col < ncols):
        raise ValueError(
            f"Panel at row {row}, col {col} is outside the {nrows} by {ncols} grid. "
            "Count rows and columns from zero."
        )
    return row, col


def _add_caption(fig, caption: str, fontsize: int) -> None:
    """Add caption text below figure, recorded so that the recipe draws it again."""
    from ._save_helpers import CAPTION_GID

    fig.text(
        0.5,
        -0.02,
        caption,
        ha="center",
        va="top",
        fontsize=fontsize,
        wrap=True,
        gid=CAPTION_GID,
    )


def add_source_line_below(fig, sources) -> None:
    """The source line below everything that is drawn on a composed figure."""
    if not sources.found:
        return
    underlying_fig = fig._fig if hasattr(fig, "_fig") else fig
    underlying_fig.canvas.draw()
    lowest = min(0.0, underlying_fig.get_tightbbox().y0)
    _write_source_line(fig, sources, lowest / underlying_fig.get_size_inches()[1])


def _add_source_line(fig, sources, caption: Optional[str], fontsize: int) -> None:
    """Write where the numbers come from below the figure and its caption."""
    underlying_fig = fig._fig if hasattr(fig, "_fig") else fig
    above = 0.0
    if caption:
        lines = caption.count("\n") + 1
        above = lines * fontsize * 1.4 / 72 / underlying_fig.get_size_inches()[1]
    _write_source_line(fig, sources, -above)


def _write_source_line(fig, sources, below: float) -> None:
    from ._save_helpers import SOURCE_GID
    from ._sources import wrap_to_width

    underlying_fig = fig._fig if hasattr(fig, "_fig") else fig
    width_in = underlying_fig.get_size_inches()[0]
    line = wrap_to_width(sources.line, width_in * 72, SOURCE_FONTSIZE)
    fig.text(
        0.0,
        below - 0.02,
        line.replace("$", r"\$"),  # plain text, never a formula
        ha="left",
        va="top",
        fontsize=SOURCE_FONTSIZE,
        gid=SOURCE_GID,
    )
    if hasattr(fig, "record"):
        fig.record.sources = list(sources.found)


def _save_figure(
    fig, output_path: Path, dpi: int, save_recipe: bool, facecolor, result: dict
) -> dict:
    """Save figure to file."""
    import figrecipe as fr

    # Determine transparency based on facecolor
    transparent = facecolor is None or (
        isinstance(facecolor, str) and facecolor.lower() in ("none", "transparent")
    )

    if save_recipe:
        img_path, recipe_path, _ = fr.save(
            fig,
            output_path,
            dpi=dpi,
            validate=False,
            verbose=False,
            facecolor=facecolor,
        )
        result["image_path"] = img_path
        result["recipe_path"] = recipe_path
    else:
        img_path, _, _ = fig.savefig(
            output_path,
            dpi=dpi,
            facecolor=facecolor,
            transparent=transparent,
            save_recipe=False,
            validate=False,
        )
        result["image_path"] = img_path

    return result


def _close_figure(fig) -> None:
    """Close figure, handling RecordingFigure wrapper."""
    import matplotlib.pyplot as plt

    plt.close(getattr(fig, "fig", fig))
