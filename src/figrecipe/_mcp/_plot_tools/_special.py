#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP plot tools: plt_step, plt_stem, plt_hexbin, plt_eventplot, plt_stackplot."""

from typing import Any, Dict, List, Optional, Union

from ._base import AxisLimits, XValues, _create


def register(mcp) -> None:  # noqa: ANN001
    """Register special-purpose plot tools on *mcp*."""

    @mcp.tool
    def plt_step(
        x: XValues,
        y: Union[List[float], str],
        output_path: str,
        data_file: Optional[str] = None,
        where: str = "mid",
        color: Optional[str] = None,
        label: Optional[str] = None,
        linestyle: str = "-",
        linewidth: float = 1.5,
        alpha: float = 1.0,
        width_mm: float = 40.0,
        height_mm: float = 28.0,
        style: str = "SCITEX",
        dpi: int = 300,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        title: Optional[str] = None,
        caption: Optional[str] = None,
        source_files: Optional[List[str]] = None,
        legend: bool = False,
        xlim: Optional[AxisLimits] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks for a step plot with horizontal/vertical segments (piecewise-constant signals, digital waveforms). Drop-in replacement for plt.step / ax.step with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x : list of float or str, or str
            X values: numbers, dates or labels, e.g.
            ["2025-10", "2025-11", "2025-12"]. Or a column name in
            data_file.
        y : list of float or str — Y data or column name in data_file.
        output_path : str
        where : str
            Step position: "pre", "mid", "post".
        color, label, linestyle, linewidth, alpha : ...
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "step",
            "x": x,
            "y": y,
            "where": where,
            "linestyle": linestyle,
            "linewidth": linewidth,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if color is not None:
            ps["color"] = color
        if label is not None:
            ps["label"] = label
        if alpha != 1.0:
            ps["alpha"] = alpha
        return _create(
            ps,
            output_path,
            width_mm=width_mm,
            height_mm=height_mm,
            style=style,
            dpi=dpi,
            xlabel=xlabel,
            ylabel=ylabel,
            title=title,
            caption=caption,
            source_files=source_files,
            legend=legend,
            xlim=xlim,
            ylim=ylim,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )

    @mcp.tool
    def plt_stem(
        y: Union[List[float], str],
        output_path: str,
        x: Optional[XValues] = None,
        data_file: Optional[str] = None,
        linefmt: str = "C0-",
        markerfmt: str = "C0o",
        basefmt: str = "C0-",
        label: Optional[str] = None,
        width_mm: float = 40.0,
        height_mm: float = 28.0,
        style: str = "SCITEX",
        dpi: int = 300,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        title: Optional[str] = None,
        caption: Optional[str] = None,
        source_files: Optional[List[str]] = None,
        legend: bool = False,
        xlim: Optional[AxisLimits] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks for a stem/lollipop plot of discrete samples (impulse responses, sparse coefficients, discrete spectra). Drop-in replacement for plt.stem / ax.stem with publication-ready defaults, CSV data auto-export, and Clew hash tracking.

        Parameters
        ----------
        y : list of float
            Heights of stems.
        output_path : str
        x : list of float or str, optional
            X positions (defaults to 0, 1, 2, …): numbers, dates or
            labels, e.g. ["2025-10", "2025-11", "2025-12"].
        linefmt : str
            Stem line format, e.g. "C0-", "b--".
        markerfmt : str
            Marker format at stem tips, e.g. "C0o", "rs".
        basefmt : str
            Baseline format, e.g. "C3-", "k-".
        label : str, optional
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "stem",
            "y": y,
            "linefmt": linefmt,
            "markerfmt": markerfmt,
            "basefmt": basefmt,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if x is not None:
            ps["x"] = x
        if label is not None:
            ps["label"] = label
        return _create(
            ps,
            output_path,
            width_mm=width_mm,
            height_mm=height_mm,
            style=style,
            dpi=dpi,
            xlabel=xlabel,
            ylabel=ylabel,
            title=title,
            caption=caption,
            source_files=source_files,
            legend=legend,
            xlim=xlim,
            ylim=ylim,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )

    @mcp.tool
    def plt_hexbin(
        x: Union[List[float], str],
        y: Union[List[float], str],
        output_path: str,
        data_file: Optional[str] = None,
        gridsize: int = 20,
        cmap: str = "Blues",
        bins: Optional[Union[int, str]] = None,
        mincnt: int = 1,
        width_mm: float = 40.0,
        height_mm: float = 28.0,
        style: str = "SCITEX",
        dpi: int = 300,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        title: Optional[str] = None,
        caption: Optional[str] = None,
        source_files: Optional[List[str]] = None,
        legend: bool = False,
        xlim: Optional[List[float]] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks to visualize dense 2D scatter as hexagonal bins (large-N joint density where scatter would over-plot). Drop-in replacement for plt.hexbin / ax.hexbin with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x, y : list of float
        output_path : str
        gridsize : int
            Number of hexagons in x direction.
        cmap : str
            "Blues", "viridis", "YlOrRd", etc.
        bins : int or "log", optional
            If "log", use log scale for counts.
        mincnt : int
            Minimum count to display a hexagon.
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "hexbin",
            "x": x,
            "y": y,
            "gridsize": gridsize,
            "cmap": cmap,
            "mincnt": mincnt,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if bins is not None:
            ps["bins"] = bins
        return _create(
            ps,
            output_path,
            width_mm=width_mm,
            height_mm=height_mm,
            style=style,
            dpi=dpi,
            xlabel=xlabel,
            ylabel=ylabel,
            title=title,
            caption=caption,
            source_files=source_files,
            legend=legend,
            xlim=xlim,
            ylim=ylim,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )

    @mcp.tool
    def plt_eventplot(
        positions: List[List[float]],
        output_path: str,
        orientation: str = "horizontal",
        lineoffsets: float = 1.0,
        linelengths: float = 0.8,
        linewidths: float = 1.0,
        colors: Optional[List[str]] = None,
        label: Optional[str] = None,
        width_mm: float = 40.0,
        height_mm: float = 28.0,
        style: str = "SCITEX",
        dpi: int = 300,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        title: Optional[str] = None,
        caption: Optional[str] = None,
        source_files: Optional[List[str]] = None,
        legend: bool = False,
        xlim: Optional[List[float]] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks for a spike raster/event plot (neural spike trains, stimulus onsets, point-process events across trials). Drop-in replacement for plt.eventplot / ax.eventplot with publication defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        positions : list of list of float
            Event positions per channel/row.
            E.g. [[0.1, 0.5, 0.9], [0.2, 0.7]] for 2 channels.
        output_path : str
        orientation : str
            "horizontal" or "vertical".
        lineoffsets : float
            Vertical spacing between channels.
        linelengths : float
            Length of each event tick.
        linewidths : float
        colors : list of str, optional
            Color per channel.
        label : str, optional
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "eventplot",
            "x": positions,
            "orientation": orientation,
            "lineoffsets": lineoffsets,
            "linelengths": linelengths,
            "linewidths": linewidths,
        }
        if colors is not None:
            ps["colors"] = colors
        if label is not None:
            ps["label"] = label
        return _create(
            ps,
            output_path,
            width_mm=width_mm,
            height_mm=height_mm,
            style=style,
            dpi=dpi,
            xlabel=xlabel,
            ylabel=ylabel,
            title=title,
            caption=caption,
            source_files=source_files,
            legend=legend,
            xlim=xlim,
            ylim=ylim,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )

    @mcp.tool
    def plt_stackplot(
        x: XValues,
        y_stacks: List[List[float]],
        output_path: str,
        labels: Optional[List[str]] = None,
        colors: Optional[List[str]] = None,
        alpha: float = 1.0,
        baseline: str = "zero",
        width_mm: float = 40.0,
        height_mm: float = 28.0,
        style: str = "SCITEX",
        dpi: int = 300,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        title: Optional[str] = None,
        caption: Optional[str] = None,
        source_files: Optional[List[str]] = None,
        legend: bool = True,
        xlim: Optional[AxisLimits] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks for a stacked area chart of additive contributions over time (population composition, cumulative shares). Drop-in replacement for plt.stackplot / ax.stackplot with publication defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x : list of float or str
            Shared X values: numbers, dates or labels, e.g.
            ["2025-10", "2025-11", "2025-12"].
        y_stacks : list of list of float
            One sublist per stack layer (same length as x).
        output_path : str
        labels : list of str, optional
            Layer labels for legend.
        colors : list of str, optional
        alpha : float
        baseline : str
            "zero", "sym", "wiggle", "weighted_wiggle".
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {"type": "stackplot", "x": x, "y": y_stacks}
        if labels is not None:
            ps["labels"] = labels
        if colors is not None:
            ps["colors"] = colors
        if alpha != 1.0:
            ps["alpha"] = alpha
        if baseline != "zero":
            ps["baseline"] = baseline
        return _create(
            ps,
            output_path,
            width_mm=width_mm,
            height_mm=height_mm,
            style=style,
            dpi=dpi,
            xlabel=xlabel,
            ylabel=ylabel,
            title=title,
            caption=caption,
            source_files=source_files,
            legend=legend,
            xlim=xlim,
            ylim=ylim,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )


# EOF
