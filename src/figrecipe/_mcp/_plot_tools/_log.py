#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP plot tools: plt_loglog, plt_semilogx, plt_semilogy."""

from typing import Any, Dict, List, Optional, Union

from ._base import AxisLimits, XValues, _create


def register(mcp) -> None:  # noqa: ANN001
    """Register log-scale line tools on *mcp*."""

    @mcp.tool
    def plt_loglog(
        x: Union[List[float], str],
        y: Union[List[float], str],
        output_path: str,
        data_file: Optional[str] = None,
        color: Optional[str] = None,
        label: Optional[str] = None,
        linestyle: str = "-",
        linewidth: float = 1.5,
        marker: Optional[str] = None,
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
        xlim: Optional[List[float]] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks to plot data on log-log axes (power laws, scaling exponents, Bode magnitude, 1/f noise). Drop-in replacement for plt.loglog / ax.loglog with publication-ready defaults, CSV data auto-export, and Clew hash tracking.

        Parameters
        ----------
        x, y : list of float or str — Data (positive) or column names.
        output_path : str
        data_file : str, optional — CSV file for column lookup.
        color, label, linestyle, linewidth, marker, alpha : ...
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "loglog",
            "x": x,
            "y": y,
            "linestyle": linestyle,
            "linewidth": linewidth,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if color is not None:
            ps["color"] = color
        if label is not None:
            ps["label"] = label
        if marker is not None:
            ps["marker"] = marker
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
    def plt_semilogx(
        x: Union[List[float], str],
        y: Union[List[float], str],
        output_path: str,
        data_file: Optional[str] = None,
        color: Optional[str] = None,
        label: Optional[str] = None,
        linestyle: str = "-",
        linewidth: float = 1.5,
        marker: Optional[str] = None,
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
        xlim: Optional[List[float]] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks to plot with a logarithmic x-axis (frequency response, concentration sweeps, log-time curves). Drop-in replacement for plt.semilogx / ax.semilogx with publication-ready defaults, CSV data auto-export, and Clew hash tracking.

        Parameters
        ----------
        x, y : list of float or str — x must be positive; or column names.
        output_path : str
        data_file : str, optional — CSV file for column lookup.
        color, label, linestyle, linewidth, marker, alpha : ...
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "semilogx",
            "x": x,
            "y": y,
            "linestyle": linestyle,
            "linewidth": linewidth,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if color is not None:
            ps["color"] = color
        if label is not None:
            ps["label"] = label
        if marker is not None:
            ps["marker"] = marker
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
    def plt_semilogy(
        x: XValues,
        y: Union[List[float], str],
        output_path: str,
        data_file: Optional[str] = None,
        color: Optional[str] = None,
        label: Optional[str] = None,
        linestyle: str = "-",
        linewidth: float = 1.5,
        marker: Optional[str] = None,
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
        """Use when the user asks to plot with a logarithmic y-axis (exponential decay, training loss curves, log-count histograms). Drop-in replacement for plt.semilogy / ax.semilogy with publication defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x : list of float or str, or str
            X values: numbers, dates or labels, e.g.
            ["2025-10", "2025-11", "2025-12"]. Or a column name in
            data_file.
        y : list of float or str — Positive data or column name.
        output_path : str
        data_file : str, optional — CSV file for column lookup.
        color, label, linestyle, linewidth, marker, alpha : ...
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "semilogy",
            "x": x,
            "y": y,
            "linestyle": linestyle,
            "linewidth": linewidth,
        }
        if data_file is not None:
            ps["data_file"] = data_file
        if color is not None:
            ps["color"] = color
        if label is not None:
            ps["label"] = label
        if marker is not None:
            ps["marker"] = marker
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


# EOF
