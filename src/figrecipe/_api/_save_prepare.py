#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-save stages of ``save_figure``: finalise the live figure, dispatch bundles.

Extracted from ``_save.py`` to keep it under the module line limit.
"""

from pathlib import Path
from typing import Optional, Tuple

from .._logging import get_logger

_log = get_logger("figrecipe")


def prepare_figure_for_save(
    fig,
    path: Path,
    *,
    validate_axis_range_alignment: bool,
    validate_axis_range_alignment_error_level: str,
) -> None:
    """Create the target directory and finalise ``fig`` for a save."""
    # Like stx.io.save: a save into a new subdirectory creates it, so
    # scripts need no os.makedirs (which the research lint forbids).
    path.parent.mkdir(parents=True, exist_ok=True)

    # Finalize tick configuration and special plot types for all axes
    from ..styles._clipping import finalize_clipping
    from ..styles._style_applier import finalize_special_plots, finalize_ticks
    from ..styles._style_loader import get_current_style_dict

    # Looking up save options must not activate a style between the original
    # render and validation. Native diagrams resolve their fonts at render time.
    style_dict = get_current_style_dict()

    for ax in fig.fig.get_axes():
        finalize_ticks(ax)
        finalize_special_plots(ax, style_dict)
        finalize_clipping(ax)

    # Draw the current layout and place the composition labels. Standard
    # subplot labels resolve title clearance against the active renderer.
    from .._wrappers._panel_labels import finalize_panel_labels

    finalize_panel_labels(fig.fig)

    # Runtime axis-range-alignment check (complements static STX-FIG001).
    # Default warning-level — per operator preference (figrecipe #134), never
    # kill the script after the PNG has been written.
    if validate_axis_range_alignment:
        from .._quality._axis_range_alignment import run_axis_range_alignment

        run_axis_range_alignment(
            fig.fig,
            validate_error_level=validate_axis_range_alignment_error_level,
        )

    # Save-time layout-conflict (overlap) check. Enumerates every visual
    # component, then consults one policy table to decide which overlaps are
    # forbidden, emitting a single warning (never raises). Opt out via the
    # style behavior flag ``behavior.check_overlap = false``.
    if style_dict.get("behavior_check_overlap", True):
        from .._quality._overlap import run_overlap_check

        run_overlap_check(fig, style=style_dict)

    # Refresh the record's figsize/dpi from the LIVE figure before anything
    # serializes or renders. The record is seeded from fig.get_size_inches()
    # at creation (_subplots), so for a figure that never resizes this is
    # byte-identical to the creation-time values -- but
    # fig.set_size_inches(...) (delegated to the matplotlib figure, not
    # recorded as a call) would otherwise leave the recipe holding the
    # ORIGINAL size while the saved PNG has the NEW one, and the replay is
    # built at record.figsize (_reproducer) -> size mismatch, validation has
    # nothing to compare. Same save-time-capture pattern as record.rcparams.
    # The mm-composed aspect path (_composition/_tile.py::_source_aspect) reads
    # record.figsize only as a FALLBACK after content_size_mm, and the saved
    # figure's true aspect IS the live figsize, so the refresh is safe and more
    # correct there. (card figrecipe-set-size-inches-after-subplots-size-
    # mismatch-20260906)
    _w, _h = (float(v) for v in fig.fig.get_size_inches())
    if (_w, _h) != (float(fig.record.figsize[0]), float(fig.record.figsize[1])):
        fig.record.figsize = (_w, _h)
    _live_dpi = int(fig.fig.get_dpi())
    if _live_dpi != int(fig.record.dpi):
        fig.record.dpi = _live_dpi


def save_bundle_if_requested(
    fig, path: Path, verbose: bool, *, dpi=None, facecolor=None
) -> Optional[Tuple]:
    """Write a ``.fig.zip`` / ``.plt.zip`` bundle; None for any other path."""
    suffixes = [s.lower() for s in path.suffixes]
    if suffixes[-2:] == [".fig", ".zip"]:
        from .._bundle._figz import Figz
        from .._bundle._pltz import Pltz

        # Create a Figz bundle with the current figure as a single panel
        figz = Figz.create(path, name=path.stem.split(".")[0])
        # Save figure as a temporary .plt.zip, then add as panel
        from .._host._project_files import scratch_folder

        with scratch_folder() as folder:
            tmp_pltz = folder / "A.plt.zip"
            Pltz.create(tmp_pltz, fig, dpi=dpi, facecolor=facecolor)
            figz.add_panel("A", tmp_pltz)
        if verbose:
            _log.success(f"Saved: {path} (Figz bundle)")
        return path, None, None

    if suffixes[-2:] == [".plt", ".zip"]:
        from .._bundle._pltz import Pltz

        Pltz.create(path, fig, dpi=dpi, facecolor=facecolor)
        if verbose:
            _log.success(f"Saved: {path} (Pltz bundle)")
        return path, None, None
    return None


__all__ = ["prepare_figure_for_save", "save_bundle_if_requested"]

# EOF
