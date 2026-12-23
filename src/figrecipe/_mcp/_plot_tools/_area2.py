#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP plot tools: plt_fill, plt_fill_betweenx, plt_contour, plt_pcolor,
plt_pcolormesh, plt_hist2d, plt_matshow."""

from typing import Any, Dict, List, Optional

from ._base import _create


def register(mcp) -> None:  # noqa: ANN001
    """Register area / grid tools on *mcp*."""

    @mcp.tool
    def plt_fill(
        x: List[float],
        y: List[float],
        output_path: str,
        color: Optional[str] = None,
        label: Optional[str] = None,
        alpha: float = 0.5,
        edgecolor: Optional[str] = None,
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
        """Use when the user asks to fill/shade an arbitrary closed polygon region (ROI overlays, annotation patches, stimulus windows). Drop-in replacement for plt.fill / ax.fill with publication-ready defaults, CSV data auto-export, and Clew hash tracking.

        Parameters
        ----------
        x, y : list of float  — Polygon vertex coordinates.
        output_path : str
        color, label : str, optional
        alpha : float  — Fill transparency (default 0.5).
        edgecolor : str, optional
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {"type": "fill", "x": x, "y": y, "alpha": alpha}
        if color is not None:
            ps["color"] = color
        if label is not None:
            ps["label"] = label
        if edgecolor is not None:
            ps["edgecolor"] = edgecolor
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
    def plt_fill_betweenx(
        y: List[float],
        x1: List[float],
        output_path: str,
        x2: Optional[List[float]] = None,
        color: Optional[str] = None,
        label: Optional[str] = None,
        alpha: float = 0.3,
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
        """Use when the user asks to shade a horizontal band between two x-curves vs y (depth profiles, vertical CI bands). Drop-in replacement for plt.fill_betweenx / ax.fill_betweenx with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        y : list of float  — Y-axis values (vertical axis).
        x1 : list of float  — Left boundary x values.
        output_path : str
        x2 : list of float, optional  — Right boundary x values (default 0).
        color, label : str, optional
        alpha : float
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {"type": "fill_betweenx", "x": y, "y": x1, "alpha": alpha}
        if x2 is not None:
            ps["y2"] = x2
        if color is not None:
            ps["color"] = color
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
    def plt_contour(
        X: List[List[float]],
        Y: List[List[float]],
        Z: List[List[float]],
        output_path: str,
        levels: int = 10,
        cmap: str = "viridis",
        colors: Optional[str] = None,
        linewidths: float = 1.0,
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
        """Use when the user asks to draw contour lines over a 2D field (iso-level curves, decision boundaries, topography). Drop-in replacement for plt.contour / ax.contour with publication-ready defaults, CSV data auto-export, and Clew hash tracking.

        Parameters
        ----------
        X, Y : 2D list of float  — Grid coordinates from np.meshgrid.
        Z : 2D list of float  — Z values (same shape as X and Y).
        output_path : str
        levels : int  — Number of contour levels.
        cmap : str
        colors : str, optional  — Single color for all lines (overrides cmap).
        linewidths : float
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "contour",
            "x": X,
            "y": Y,
            "z": Z,
            "levels": levels,
            "cmap": cmap,
            "linewidths": linewidths,
        }
        if colors is not None:
            ps["colors"] = colors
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
    def plt_pcolormesh(
        X: List[List[float]],
        Y: List[List[float]],
        C: List[List[float]],
        output_path: str,
        cmap: str = "viridis",
        vmin: Optional[float] = None,
        vmax: Optional[float] = None,
        shading: str = "auto",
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
        """Use when the user asks to render a 2D field on a (possibly non-uniform) grid as colored cells (time-frequency maps, spatial fields). Drop-in replacement for plt.pcolormesh / ax.pcolormesh with publication defaults, CSV auto-export, Clew tracking.

        Parameters
        ----------
        X, Y : 2D list of float  — Grid coordinates.
        C : 2D list of float  — Color values.
        output_path : str
        cmap : str
        vmin, vmax : float, optional
        shading : str  — "auto", "flat", "gouraud".
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "pcolormesh",
            "x": X,
            "y": Y,
            "z": C,
            "cmap": cmap,
            "shading": shading,
        }
        if vmin is not None:
            ps["vmin"] = vmin
        if vmax is not None:
            ps["vmax"] = vmax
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
    def plt_hist2d(
        x: List[float],
        y: List[float],
        output_path: str,
        bins: int = 20,
        cmap: str = "Blues",
        vmin: Optional[float] = None,
        vmax: Optional[float] = None,
        density: bool = False,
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
        """Use when the user asks for a 2D histogram/density of paired samples (joint distributions, x-y density of large datasets). Drop-in replacement for plt.hist2d / ax.hist2d with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x, y : list of float  — Data points.
        output_path : str
        bins : int  — Number of bins in each dimension.
        cmap : str
        vmin, vmax : float, optional
        density : bool  — Normalize to density.
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "hist2d",
            "x": x,
            "y": y,
            "bins": bins,
            "cmap": cmap,
        }
        if vmin is not None:
            ps["vmin"] = vmin
        if vmax is not None:
            ps["vmax"] = vmax
        if density:
            ps["density"] = density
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
    def plt_matshow(
        data: List[List[float]],
        output_path: str,
        cmap: str = "viridis",
        vmin: Optional[float] = None,
        vmax: Optional[float] = None,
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
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks to visualize a matrix with labeled rows/columns (correlation, confusion, connectivity matrices). Drop-in replacement for plt.matshow / ax.matshow with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        data : 2D list of float  — Matrix to display.
        output_path : str
        cmap : str
        vmin, vmax : float, optional
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {"type": "matshow", "data": data, "cmap": cmap}
        if vmin is not None:
            ps["vmin"] = vmin
        if vmax is not None:
            ps["vmax"] = vmax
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
            xlim=None,
            ylim=None,
            stat_annotations=stat_annotations,
            stats_results=stats_results,
        )


# EOF
