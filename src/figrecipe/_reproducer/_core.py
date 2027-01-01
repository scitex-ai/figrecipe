#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Core reproduction logic for figure reproduction."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
from matplotlib.axes import Axes

from .._host._hosting import HostRefusal, is_hosted
from .._host._limits import check_calls, check_panels
from .._host._project_files import open_named, recipe_files, scratch_folder
from .._host._size import fitting_dpi
from .._host._tex import check_offered
from .._host._tex_choice import check_recipe_tex
from .._host._turn import drawing
from .._host._work import check_call
from .._recorder import CallRecord, FigureRecord
from .._recorder._call_artists import note_call
from .._serializer import load_recipe
from .._serializer._clew import collecting_inputs, record_input
from .._serializer._derived_sources import snapshot_sources
from .._utils._bundle import resolve_recipe_path
from .._utils._grid import grid_id, parse_grid_id
from ._colorbars import _replay_colorbars
from ._replay_argfix import apply_arg_fixups
from ._replay_dispatch import find_special_handler
from ._warnings import ReplayFailureWarning


def reproduce(
    path: Union[str, Path],
    calls: Optional[List[str]] = None,
    skip_decorations: bool = False,
    apply_overrides: bool = True,
):
    """Reproduce a figure from a recipe file.

    Parameters
    ----------
    path : str or Path
        Path to recipe. Supports multiple formats:
        - .yaml/.yml file: Direct recipe file
        - .png/.jpg/etc: Image with associated .yaml
        - Directory: Bundle containing recipe.yaml
        - .zip: ZIP archive containing recipe.yaml
    calls : list of str, optional
        If provided, only reproduce these specific call IDs.
    skip_decorations : bool
        If True, skip decoration calls (labels, legends, etc.).
    apply_overrides : bool
        If True (default), apply .overrides.json if it exists.
        This preserves manual GUI editor changes.

    Returns
    -------
    fig : RecordingFigure
        Reproduced figure (same type as subplots() returns).
    axes : RecordingAxes or ndarray of RecordingAxes
        Reproduced axes (single if 1x1, otherwise numpy array).

    Examples
    --------
    >>> import figrecipe as fr
    >>> fig, ax = fr.reproduce("experiment_001.yaml")
    >>> fig, ax = fr.reproduce("experiment_001.png")  # Also works
    >>> fig, ax = fr.reproduce("figure_bundle/")      # Directory bundle
    >>> fig, ax = fr.reproduce("figure.zip")          # ZIP bundle
    >>> plt.show()
    """
    # Collect every file read while rebuilding (recipe, its data files,
    # overrides): the reproduced figure is derived from exactly these.
    with recipe_files(path), scratch_folder("figrecipe_bundle_") as unpacked:
        # Resolve path to actual recipe YAML (handles directories, ZIPs, images)
        path, from_zip = resolve_recipe_path(path, unpacked)
        with collecting_inputs() as sources:
            fig_axes = _reproduce_from_path(
                path,
                calls,
                skip_decorations,
                apply_overrides,
                temporary_data_dir=from_zip.resolve() if from_zip else None,
            )
    fig = fig_axes[0]
    if from_zip is None and getattr(fig, "record", None) is not None:
        snapshot_sources(fig.record, sources)
    return fig_axes


def _reproduce_from_path(
    path, calls, skip_decorations, apply_overrides, *, temporary_data_dir
):
    """Load the recipe at ``path`` (+ overrides) and rebuild the figure."""
    record = load_recipe(path, temporary_data_dir=temporary_data_dir)
    manual_overrides = {}

    # Check for override file and merge if exists
    if apply_overrides:
        overrides_path = path.with_suffix(".overrides.json")
        if overrides_path.exists():
            import json

            record_input(overrides_path)  # read below -> a figure input
            with open_named(overrides_path, "r") as f:
                data = json.load(f)
            check_offered(data)
            check_recipe_tex(data)

            # Apply style overrides
            manual_overrides = data.get("manual_overrides", {})
            if manual_overrides:
                if record.style is None:
                    record.style = {}
                record.style.update(manual_overrides)

            # Apply call overrides (kwargs changes from editor)
            call_overrides = data.get("call_overrides", {})
            if call_overrides:
                for ax_key, ax_record in record.axes.items():
                    for call in ax_record.calls:
                        if call.id in call_overrides:
                            call.kwargs.update(call_overrides[call.id])

    figure, axes = reproduce_from_record(
        record, calls=calls, skip_decorations=skip_decorations
    )
    if manual_overrides:
        # The recorded calls drew the labels with the sizes they name. The
        # person chose these later, so they win.
        from ..styles._font_overrides import apply_font_overrides

        for axis in figure.get_axes():
            apply_font_overrides(axis, manual_overrides)
    return figure, axes


def reproduce_from_record(
    record: FigureRecord,
    calls: Optional[List[str]] = None,
    skip_decorations: bool = False,
):
    """Reproduce a figure from a FigureRecord.

    Parameters
    ----------
    record : FigureRecord
        The figure record to reproduce.
    calls : list of str, optional
        If provided, only reproduce these specific call IDs.
    skip_decorations : bool
        If True, skip decoration calls.

    Returns
    -------
    fig : RecordingFigure
        Reproduced figure (wrapped).
    axes : RecordingAxes or ndarray of RecordingAxes
        Reproduced axes (wrapped, numpy array for multi-axes).
    """
    check_offered(record)
    check_recipe_tex(record)
    check_calls(sum(len(a.calls) + len(a.decorations) for a in record.axes.values()))

    # mm-based composed figures (plt.compose) key their panels "ax_mm_*" and
    # position each via add_axes(bbox); the grid model below can't represent that
    # (every ax_mm_* collapses to grid cell (0,0) -> only one panel survives, wrong
    # size). Rebuild them faithfully via the dedicated mm reproducer.
    # Restore the recipe's captured rcParams (a loaded theme like SCITEX_STYLE,
    # or ANY globally-set rcParam) for the entire grid build, so every artist
    # renders under the identical environment as the original. rc_context scopes
    # it -- reproduce never leaks rcParams to the caller.
    from ..styles._rcparams import apply_recorded_rcparams
    from ._mm_compose import is_mm_composed, reproduce_mm_composed

    if is_mm_composed(record):
        figure, axes = reproduce_mm_composed(record)
    else:
        with drawing():
            apply_recorded_rcparams(record.rcparams or {})
            figure, axes = _reproduce_grid(record, calls, skip_decorations)

    figure._replayed = True
    return figure, axes


def _reproduce_grid(
    record: FigureRecord,
    calls: Optional[List[str]] = None,
    skip_decorations: bool = False,
):
    """Build the grid figure (runs inside the caller's rc_context)."""
    from .._recorder import Recorder
    from .._wrappers import RecordingAxes, RecordingFigure

    # Determine grid size from axes positions
    max_row = 0
    max_col = 0
    for ax_key in record.axes.keys():
        parsed = parse_grid_id(ax_key)
        if parsed is not None:
            max_row = max(max_row, parsed[0])
            max_col = max(max_col, parsed[1])

    nrows = max_row + 1
    ncols = max_col + 1
    check_panels(nrows, ncols)

    # Create figure
    import matplotlib.pyplot as plt

    fig, mpl_axes = plt.subplots(
        nrows,
        ncols,
        figsize=record.figsize,
        dpi=fitting_dpi(record.figsize, record.dpi),
        constrained_layout=record.constrained_layout,
        sharex=record.sharex,
        sharey=record.sharey,
    )

    # Apply layout if recorded (skip if constrained_layout is used)
    if record.layout is not None and not record.constrained_layout:
        fig.subplots_adjust(**record.layout)

    # Ensure axes is 2D array
    if nrows == 1 and ncols == 1:
        axes_2d = np.array([[mpl_axes]])
    else:
        axes_2d = np.atleast_2d(mpl_axes)
        if nrows == 1:
            axes_2d = axes_2d.reshape(1, -1)
        elif ncols == 1:
            axes_2d = axes_2d.reshape(-1, 1)

    # Apply style BEFORE replaying calls (to match original order:
    # style is applied during subplots(), then user creates plots/decorations)
    if record.style is not None:
        from ..styles._internal import apply_style_mm

        for row in range(nrows):
            for col in range(ncols):
                apply_style_mm(axes_2d[row, col], record.style)

    # Result cache for resolving references (e.g., clabel needs ContourSet from contour)
    result_cache: Dict[str, Any] = {}
    # Each axes' own results, snapshotted right after it replays. Call ids are
    # only unique per axes in a composed recipe (every panel has its own
    # ``imshow_000``), so a colorbar must look its mappable up here, not in the
    # shared cache a later panel may have overwritten.
    axes_caches: Dict[str, Dict[str, Any]] = {}

    # Replay calls on each axes
    for ax_key, ax_record in record.axes.items():
        parsed = parse_grid_id(ax_key)
        row, col = parsed if parsed else (0, 0)

        ax = axes_2d[row, col]

        # Replay this axes' calls, decorations, and inset sub-panels.
        from ._replay_axes import replay_axes_calls

        replay_axes_calls(
            ax, ax_record, calls, skip_decorations, result_cache, record.style
        )
        axes_caches[ax_key] = {
            c.id: result_cache[c.id] for c in ax_record.calls if c.id in result_cache
        }

        # Apply panel visibility
        if not getattr(ax_record, "visible", True):
            ax.set_visible(False)

    # Replay recorded colorbars (exact reproduction)
    _replay_colorbars(fig, axes_2d, record, result_cache, axes_caches)

    # Per-axes post-replay finalization passes (tick/special-plot finalizers,
    # imshow tick-suppression, recorded-limit reapply). Order is load-bearing;
    # see ._finalize_axes for the rationale of each pass.
    from ._finalize_axes import finalize_reproduced_axes

    finalize_reproduced_axes(
        fig, axes_2d, record, nrows, ncols, calls, skip_decorations
    )

    # Line widths are NOT post-processed: apply_style_mm() set lines.linewidth
    # from linewidth_mm pre-replay; signal/explicit lw= replay as recorded.
    # (A prior apply_line_styles() forced trace width on all lines -> MSE ~363.)

    # Apply figure-level labels if recorded
    if record.suptitle is not None:
        text = record.suptitle.get("text", "")
        kwargs = record.suptitle.get("kwargs", {}).copy()
        # Only add y=1.02 if not using constrained_layout (which handles positioning)
        if "y" not in kwargs and not record.constrained_layout:
            kwargs["y"] = 1.02
        fig.suptitle(text, **kwargs)

    if record.supxlabel is not None:
        text = record.supxlabel.get("text", "")
        kwargs = record.supxlabel.get("kwargs", {})
        fig.supxlabel(text, **kwargs)

    if record.supylabel is not None:
        text = record.supylabel.get("text", "")
        kwargs = record.supylabel.get("kwargs", {})
        fig.supylabel(text, **kwargs)

    # Replay figure-level fig.text() annotations
    for txt_entry in record.figure_texts:
        fig.text(
            txt_entry["x"],
            txt_entry["y"],
            txt_entry.get("s", ""),
            **txt_entry.get("kwargs", {}),
        )

    # Wrap in Recording types (same as subplots() returns)
    recorder = Recorder()
    recorder._figure_record = record

    # Wrap axes in RecordingAxes
    wrapped_axes = np.empty((nrows, ncols), dtype=object)
    for i in range(nrows):
        for j in range(ncols):
            wrapped_axes[i, j] = RecordingAxes(axes_2d[i, j], recorder, position=(i, j))

    # Create RecordingFigure
    wrapped_fig = RecordingFigure(fig, recorder, wrapped_axes.tolist())

    # Restore mm_layout for consistent cropping during save
    if record.mm_layout is not None:
        wrapped_fig._mm_layout = record.mm_layout

    # Reproduce panel labels if recorded. Composed figures re-run the same
    # decoration-aware placement compose used (see _composition._panel_labels).
    if record.panel_labels is not None and record.panel_labels.get("mode") == "compose":
        from .._composition._panel_labels import replay_compose_panel_labels

        axes_by_key = {
            grid_id(i, j): axes_2d[i, j] for i in range(nrows) for j in range(ncols)
        }
        replay_compose_panel_labels(fig, record.panel_labels, axes_by_key)
    elif record.panel_labels is not None:
        labels = record.panel_labels.get("labels")
        loc = record.panel_labels.get("loc", "upper left")
        offset = tuple(record.panel_labels.get("offset", (-0.1, 1.05)))
        fontsize = record.panel_labels.get("fontsize")
        fontweight = record.panel_labels.get("fontweight", "bold")
        color = record.panel_labels.get("color")
        extra_kwargs = record.panel_labels.get("kwargs", {})
        if color is not None:
            extra_kwargs["color"] = color
        wrapped_fig.add_panel_labels(
            labels=labels,
            loc=loc,
            offset=offset,
            fontsize=fontsize,
            fontweight=fontweight,
            **extra_kwargs,
        )

    # Return in appropriate format (matching subplots() behavior)
    if nrows == 1 and ncols == 1:
        return wrapped_fig, wrapped_axes[0, 0]
    elif nrows == 1:
        return wrapped_fig, np.array(wrapped_axes[0], dtype=object)
    elif ncols == 1:
        return wrapped_fig, np.array(wrapped_axes[:, 0], dtype=object)
    else:
        return wrapped_fig, wrapped_axes


def _replay_call(
    ax: Axes,
    call: CallRecord,
    result_cache: Optional[Dict[str, Any]] = None,
    coerce_sequences: bool = False,
) -> Any:
    """Replay a single call on an axes.

    Parameters
    ----------
    ax : Axes
        The matplotlib axes.
    call : CallRecord
        The call to replay.
    result_cache : dict, optional
        Cache mapping call_id -> result for resolving references.
    coerce_sequences : bool
        If True, promote reconstructed plain-sequence positional args (and
        sequence kwargs) to numpy arrays via ``coerce_sequence_arg``. Used by
        the inset/embed replay path, where sub-panel array args round-trip as
        ruamel ``CommentedSeq`` lists (the data-file loader does not descend
        into subpanels) and would otherwise reach array-arg plotters like
        ``streamplot`` as raw lists, failing on ``.shape``.

    Returns
    -------
    Any
        Result of the matplotlib call.
    """
    if result_cache is None:
        result_cache = {}

    method_name = call.function

    # Methods that do not replay as a plain axes call (figrecipe helpers,
    # reconstructed objects, seaborn). Match order matters — see _replay_dispatch.
    handler = find_special_handler(method_name)
    if is_hosted():
        check_call(method_name, *_reconstruct_call_args(call, result_cache, False))
    if handler is not None:
        result = handler(ax, call, result_cache)
        note_call(call, result)
        return result

    # Only public drawing methods are ever recorded.
    method = None if method_name.startswith("_") else getattr(ax, method_name, None)

    if method is None:
        # The recipe asks for a call this figrecipe cannot make. Replaying the
        # rest and saying nothing produces a figure that is missing whatever
        # that call drew, while every other signal reports success — the recipe
        # loaded, no exception, no warning. Only a pixel comparison would
        # notice, and only if the missing call happened to move enough pixels
        # to clear the MSE threshold.
        #
        # The realistic cause is version drift, not a hand-edited file: a recipe
        # written by a newer figrecipe (or against a newer matplotlib) replayed
        # by an older one skips exactly the methods the older one lacks. That
        # gets more likely the longer a recipe lives, which is the entire point
        # of recipes.
        import warnings

        warnings.warn(
            f"Failed to replay {method_name}: no such method on "
            f"{type(ax).__name__}. The recipe asks for a call this version "
            f"cannot make, so the reproduced figure is MISSING whatever it "
            f"drew. This usually means the recipe was written by a newer "
            f"figrecipe or matplotlib than the one replaying it — check the "
            f"versions before trusting the output.",
            ReplayFailureWarning,
            stacklevel=2,
        )
        return None

    args, kwargs = _reconstruct_call_args(call, result_cache, coerce_sequences)

    # Repair arguments that could not survive serialization verbatim. A fixup
    # may also refuse the call outright (legacy tick labels with no authored
    # positions), in which case replaying it would MISLABEL the axis.
    fixed = apply_arg_fixups(ax, method_name, args, kwargs)
    if fixed.skipped:
        return None

    # Call the method
    try:
        result = method(*fixed.args, **fixed.kwargs)
    except HostRefusal:
        raise
    except Exception as e:
        # Log warning but continue
        import warnings

        warnings.warn(f"Failed to replay {method_name}: {e}", ReplayFailureWarning)
        return None
    note_call(call, result)
    return result


def _reconstruct_call_args(
    call: CallRecord,
    result_cache: Dict[str, Any],
    coerce_sequences: bool,
) -> tuple:
    """Rebuild a recorded call's ``(args, kwargs)`` from their serialized form."""
    from ._reconstruct import (
        coerce_sequence_arg,
        reconstruct_kwargs,
        reconstruct_value,
    )

    args = []
    for arg_data in call.args:
        value = reconstruct_value(arg_data, result_cache)
        if coerce_sequences:
            value = coerce_sequence_arg(value)
        args.append(value)

    kwargs = reconstruct_kwargs(call.kwargs)
    if coerce_sequences:
        kwargs = {k: coerce_sequence_arg(v) for k, v in kwargs.items()}

    return args, kwargs


__all__ = [
    "reproduce",
    "reproduce_from_record",
]
