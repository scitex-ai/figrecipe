#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP plot tools: plt_specgram, plt_psd."""

from typing import Any, Dict, List, Optional

from ._base import _create


def register(mcp) -> None:  # noqa: ANN001
    """Register spectral plot tools on *mcp*."""

    @mcp.tool
    def plt_specgram(
        x: List[float],
        output_path: str,
        data_file: Optional[str] = None,
        Fs: float = 1.0,
        NFFT: int = 256,
        noverlap: int = 128,
        cmap: str = "viridis",
        scale: str = "dB",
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
        xlim: Optional[List[float]] = None,
        ylim: Optional[List[float]] = None,
        stat_annotations: Optional[List[Dict[str, Any]]] = None,
        stats_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Use when the user asks for a spectrogram / time-frequency plot of a 1D signal (audio/EEG/LFP STFT, vibration analysis). Drop-in replacement for plt.specgram / ax.specgram with publication defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x : list of float
            1D time-series signal.
        output_path : str
        Fs : float
            Sampling frequency in Hz.
        NFFT : int
            FFT window length.
        noverlap : int
            Overlap between windows.
        cmap : str
        scale : str
            "dB" or "linear".
        vmin, vmax : float, optional
            Color scale limits.
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "specgram",
            "x": x,
            "Fs": Fs,
            "NFFT": NFFT,
            "noverlap": noverlap,
            "cmap": cmap,
            "scale": scale,
        }
        if data_file is not None:
            ps["data_file"] = data_file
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
    def plt_psd(
        x: List[float],
        output_path: str,
        data_file: Optional[str] = None,
        Fs: float = 1.0,
        NFFT: int = 256,
        noverlap: int = 128,
        color: Optional[str] = None,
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
        """Use when the user asks to plot a signal's power spectral density (Welch PSD of EEG/LFP/vibration/audio, 1/f fits). Drop-in replacement for plt.psd / ax.psd with publication-ready defaults, CSV auto-export, and Clew hash tracking.

        Parameters
        ----------
        x : list of float
            1D time-series signal.
        output_path : str
        Fs : float
            Sampling frequency in Hz.
        NFFT : int
            FFT window length.
        noverlap : int
            Window overlap.
        color, label : str, optional
        width_mm, height_mm, style, dpi, xlabel, ylabel, title, caption : ...
        legend, xlim, ylim, stat_annotations, stats_results : ...
        source_files : list of str, optional  — Project files that inline numbers
            came from; their recorded origin is written under the figure.

        Returns
        -------
        dict — {"image_path", "recipe_path", "success", "warnings"}
        """
        ps: Dict[str, Any] = {
            "type": "psd",
            "x": x,
            "Fs": Fs,
            "NFFT": NFFT,
            "noverlap": noverlap,
        }
        if data_file is not None:
            ps["data_file"] = data_file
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


# EOF
