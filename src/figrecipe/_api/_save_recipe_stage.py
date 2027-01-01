#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recipe stage of ``save_figure``: half-save rollback and validation report.

Extracted from ``_save.py`` to keep it under the module line limit.
"""

from contextlib import contextmanager
from functools import wraps
from inspect import signature
from pathlib import Path
from typing import Optional

from .._host._project_files import (
    output_files,
    remove_file,
    remove_tree,
    scratch_folder,
)
from .._host._tex_choice import allow_tex
from .._host._turn import turn
from .._logging import get_logger
from ._save_config import (
    RASTER_EXTENSIONS,
    VECTOR_FONT_PARAMS,
    format_saved_target,
    resolve_save_paths,
)

_log = get_logger("figrecipe")


def one_save(save):
    """Hold the turn to draw, and lend the save a folder for its scratch files."""
    parameters = signature(save)

    @wraps(save)
    def saving(fig, path, *args, **kwargs):
        image_format = parameters.bind_partial(
            fig, path, *args, **kwargs
        ).arguments.get("image_format")
        with (
            turn(),
            allow_tex(),  # the check draws what was just drawn
            output_files(path) as place,
            scratch_folder("figrecipe-save-") as folder,
            _replay_vector_fonttype(fig, place, image_format),
            _place_shared_labels(fig, place, image_format),
        ):
            saved = save(fig, place, *args, **kwargs, _work_dir=folder)
        if place is path or not isinstance(saved, tuple):
            return saved
        # Tell the caller the names it knows, not the real folder behind them.
        here = Path(path).parent
        return tuple(here / p.name if isinstance(p, Path) else p for p in saved)

    return saving


def _label_moves(mpl_fig, labels):
    """Measure labels and panel ink in inches and return figure positions."""
    for artist, _, _ in labels:
        artist.set_visible(False)
    try:
        mpl_fig.draw_without_rendering()
        ink = mpl_fig.get_tightbbox()
    finally:
        for artist, _, _ in labels:
            artist.set_visible(True)

    if ink is None:
        return
    width, height = mpl_fig.get_size_inches()
    pad = 2 / 72
    for artist, options, method in labels:
        box = artist.get_window_extent().transformed(mpl_fig.dpi_scale_trans.inverted())
        x, y = artist.get_position()
        if method == "suptitle":
            shift = max(0, ink.y1 + pad - box.y0) / height
            if shift:
                yield artist, options, "y", y, y + shift
        elif method == "supxlabel":
            shift = max(0, box.y1 + pad - ink.y0) / height
            if shift:
                yield artist, options, "y", y, y - shift
        else:
            shift = max(0, box.x1 + pad - ink.x0) / width
            if shift:
                yield artist, options, "x", x, x - shift


@contextmanager
def _place_shared_labels(fig, path, image_format):
    """Move default composed labels for this export and record their positions."""
    record = getattr(fig, "record", None)
    if (
        getattr(fig, "_replayed", False)
        or getattr(record, "composition_mode", None) != "mm"
        or (getattr(fig, "_mm_layout", None) or {}).get("preserve_canvas")
    ):
        yield
        return

    path = Path(path)
    if [s.lower() for s in path.suffixes[-2:]] in ([".plt", ".zip"], [".fig", ".zip"]):
        yield
        return
    image_path, _, output_format = resolve_save_paths(path, image_format)
    if (
        image_path.suffix.lower() not in RASTER_EXTENSIONS
        and output_format not in VECTOR_FONT_PARAMS
    ):
        yield
        return

    mpl_fig = fig.fig
    labels = []
    manual_positions = []
    has_shared_labels = False
    for method, coord in (("suptitle", "y"), ("supxlabel", "y"), ("supylabel", "x")):
        label = getattr(record, method)
        artist = getattr(mpl_fig, f"_{method}", None)
        if label is None or artist is None or not artist.get_visible():
            continue
        options = label["kwargs"]
        initial = getattr(artist, "_figrecipe_initial_shared_position", None)
        if initial is None or not artist.get_text() or "transform" in options:
            continue
        has_shared_labels = True
        current = artist.get_position()
        if current != initial:
            changed = {
                axis: now
                for axis, now, before in zip(("x", "y"), current, initial)
                if now != before
            }
            manual_positions.append((options, options.copy(), changed))
        elif coord not in options:
            labels.append((artist, options, method))

    moves = list(_label_moves(mpl_fig, labels)) if labels else []
    previous_geometry = (record.content_bbox, record.panel_bbox, record.content_size_mm)
    saved = False
    try:
        if has_shared_labels:
            record.content_bbox = None
        for artist, options, coord, _, position in moves:
            getattr(artist, f"set_{coord}")(position)
            options[coord] = position
        for options, _, changed in manual_positions:
            options.update(changed)
        yield
        saved = True
    finally:
        for artist, options, coord, position, _ in moves:
            getattr(artist, f"set_{coord}")(position)
            options.pop(coord, None)
        for options, original, _ in manual_positions:
            options.clear()
            options.update(original)
        if moves or (has_shared_labels and not saved):
            record.content_bbox, record.panel_bbox, record.content_size_mm = (
                previous_geometry
            )


@contextmanager
def _replay_vector_fonttype(fig, path, image_format):
    """Restore recorded encoding while the vector backend writes a replay."""
    if getattr(fig, "_replayed", False):
        _, _, output_format = resolve_save_paths(Path(path), image_format)
        key = VECTOR_FONT_PARAMS.get(output_format)
        settings = fig.record.rcparams or {}
        if key in settings:
            import matplotlib as mpl

            from ..styles._rcparams import apply_recorded_rcparams

            with mpl.rc_context():
                apply_recorded_rcparams({key: settings[key]})
                yield
            return
    yield


def _roll_back_image_side_on_recipe_failure(
    image_path: Path,
    yaml_path: Path,
    data_dir: Path,
    single_csv: Optional[Path],
    pre_existing: dict,
) -> bool:
    """Undo the artifacts THIS save created, after its recipe write failed.

    A figure save declares a pair (image + recipe); a recipe write that raises
    (e.g. a non-YAML-able object in the record) leaves the already-written
    image on disk with no recipe to replay it -- a half-saved figure that looks
    saved (card figrecipe-save-leaves-a-png-with-no-recipe-when-the-recipe-
    write-fails). ``save_recipe`` also writes data sidecars (<stem>_data/ for
    separate format, <stem>.csv for single) before the YAML, which would be
    orphaned too.

    Destructive-safety (the card's explicit caution): only artifacts that THIS
    call CREATED are removed. ``pre_existing`` maps each artifact path to
    whether it existed before the save began; an artifact that pre-existed was
    displaced by an overwrite and is KEPT (deleting it would empty the user's
    path -- worse than the half-save). The YAML itself is NEVER deleted here:
    the serializer writes it via an atomic temp-file + os.replace, so a failed
    recipe write never leaves a partial YAML at the final path -- the old YAML
    (if any) is intact, and deleting it would be pure data loss.

    Returns True if the image was removed, False if it was kept.
    """
    removed, kept = [], []

    def _cleanup(p: Path, name: str):
        if not (p.exists() or p.is_symlink()):
            return
        if pre_existing.get(p, False):
            kept.append(f"{name} (KEPT -- pre-existed; this save overwrote it)")
            return
        try:
            if p.is_dir():
                remove_tree(p)
            else:
                remove_file(p)
            removed.append(name)
        except OSError as e:
            kept.append(f"{name} (remove failed: {e})")

    img_removed = True
    _cleanup(image_path, image_path.name)
    img_removed = image_path.name in removed
    _cleanup(data_dir, f"{data_dir.name}/ (dir)")
    if single_csv is not None and single_csv != image_path:
        _cleanup(single_csv, single_csv.name)

    state = "removed" if img_removed else "KEPT"
    _log.warning(
        f"Recipe write failed after the image was written. "
        f"image={image_path} [{state}]; recipe={yaml_path} [kept -- the "
        f"serializer's atomic write left it intact or absent]. "
        f"Removed this save's artifacts: {', '.join(removed) or '-'}. "
        f"Kept pre-existing: {', '.join(kept) or '-'}. "
        + (
            "No (image-without-recipe) half-pair left on disk."
            if img_removed
            else "NOTE: the image path was KEPT because a figure already existed there; it now has no matching recipe for THIS save."
        )
    )
    return img_removed


@contextmanager
def record_raster_background(record, transparent, facecolor, *, dpi=None):
    """Store raster export settings while writing the associated recipes."""
    from matplotlib.colors import to_rgba

    # Matplotlib treats the "none" sentinel differently from an alpha-zero RGBA.
    if isinstance(facecolor, str) and facecolor.lower() == "none":
        facecolor = "none"
    elif facecolor is not None and not (
        isinstance(facecolor, str) and facecolor == "auto"
    ):
        facecolor = list(to_rgba(facecolor))

    previous = (record.output_transparent, record.output_facecolor, record.output_dpi)
    record.output_transparent = transparent
    record.output_facecolor = facecolor
    record.output_dpi = dpi
    try:
        yield
    finally:
        record.output_transparent, record.output_facecolor, record.output_dpi = previous


def save_paired_recipe(
    fig, image_path, yaml_path, image_pre_existed, include_data, data_format, csv_format
):
    """Write the recipe, removing new image and data files if that write fails."""
    from .._serializer._save import record_output_rcparam

    data_dir = image_path.with_name(f"{image_path.stem}_data")
    single_csv = (
        image_path.with_suffix(".csv")
        if data_format == "csv" and csv_format == "single"
        else None
    )
    pre_existing = {
        image_path: image_pre_existed,
        data_dir: data_dir.exists() or data_dir.is_symlink(),
    }
    if single_csv is not None:
        pre_existing[single_csv] = single_csv.exists() or single_csv.is_symlink()

    key = VECTOR_FONT_PARAMS.get(image_path.suffix[1:].lower())
    try:
        with record_output_rcparam(fig.record, key):
            fig.save_recipe(
                yaml_path,
                include_data=include_data,
                data_format=data_format,
                csv_format=csv_format,
            )
    except Exception:
        _roll_back_image_side_on_recipe_failure(
            image_path, yaml_path, data_dir, single_csv, pre_existing
        )
        raise


def scratch_recipe(
    fig, work_dir: Path, yaml_path: Path, include_data, data_format, csv_format
) -> Path:
    """Write a second copy of the recipe (and data) into ``work_dir`` for validation.

    Validation replays a recipe; replaying the one just saved would read the
    run's own outputs back (a Clew input). The scratch copy lives outside the
    project and is written without recording.
    """
    from .._serializer._clew import not_recording

    with not_recording():
        return Path(
            fig.save_recipe(
                Path(work_dir) / yaml_path.name,
                include_data=include_data,
                data_format=data_format,
                csv_format=csv_format,
            )
        )


def validate_and_report(
    fig,
    saved_yaml,
    image_path: Path,
    yaml_path: Path,
    *,
    validate_mse_threshold: float,
    validate_error_level: str,
    verbose: bool,
):
    """Validate the saved recipe reproduces the figure; report and return."""
    from .._quality._validator import validate_on_save

    result = validate_on_save(
        fig,
        saved_yaml,
        mse_threshold=validate_mse_threshold,
        image_path=image_path,
    )
    if verbose:
        # image + recipe collapse to fig.{png,yaml}. Through scitex-logging:
        # green SUCC when reproducible, red ERROR *with the reason* otherwise
        # (not a bare "FAILED"). "Reproducibility Validation" = we validated
        # that the recipe reproduces the figure.
        target = format_saved_target(image_path, yaml_path)
        if result.valid and result.mse == 0:
            _log.success(
                f"Saved: {target} (Reproducibility Validation: {result.status})"
            )
        elif result.valid:
            _log.warning(
                f"Saved: {target} (Reproducibility Validation: {result.status}; "
                f"MSE={result.mse:.6g})"
            )
        else:
            # Point at the persisted reproduced figure so the divergence is
            # inspectable (saved beside the figure as <stem>-not-reproduced.<ext>).
            hint = ""
            if getattr(result, "not_reproduced_path", None):
                from pathlib import Path as _P

                hint = f"; see {_P(result.not_reproduced_path).name}"
            _log.error(
                f"Saved: {target} "
                f"(Reproducibility Validation: FAILED - {result.message}{hint})"
            )
    if not result.valid:
        msg = f"Reproducibility validation failed (MSE={result.mse:.1f}): {result.message}"
        if validate_error_level == "error":
            raise ValueError(msg)
        elif validate_error_level == "warning":
            import warnings

            warnings.warn(msg, UserWarning)
        # "debug" level: silent, just return the result
    return image_path, yaml_path, result


__all__ = [
    "_roll_back_image_side_on_recipe_failure",
    "scratch_recipe",
    "validate_and_report",
]

# EOF
