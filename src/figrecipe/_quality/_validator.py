#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducibility validation for figrecipe recipes."""

import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np


@dataclass
class ValidationResult:
    """Result of reproducibility validation.

    Attributes
    ----------
    valid : bool
        True if dimensions match and MSE is within tolerance, unless changed
        pixels accompany a legend font mismatch.
    mse : float
        Mean squared error between original and reproduced images.
    psnr : float
        Peak signal-to-noise ratio (higher is better, inf if identical).
    max_diff : float
        Maximum pixel difference (0-255 scale).
    size_original : tuple
        (height, width) of original image.
    size_reproduced : tuple
        (height, width) of reproduced image.
    same_size : bool
        True if dimensions match exactly.
    file_size_diff : int
        Difference in file sizes (bytes).
    message : str
        Human-readable summary.
    """

    valid: bool
    mse: float
    psnr: float
    max_diff: float
    size_original: tuple
    size_reproduced: tuple
    same_size: bool
    file_size_diff: int
    message: str
    # On failure, the reproduced figure is persisted here (``<stem>-not-
    # reproduced.<ext>`` beside the saved figure) for visual inspection; None
    # when validation passes or no image path was provided.
    not_reproduced_path: Optional[str] = None
    # Replay problems observed WHILE reproducing, in the order they occurred.
    # A pixel diff says the figure changed; these say WHY. Empty when replay
    # was clean — which, on a failed validation, is itself informative: it
    # means the divergence came from rendering rather than from a call that
    # could not be replayed.
    replay_warnings: Tuple[str, ...] = ()

    def __repr__(self) -> str:
        status = "VALID" if self.valid else "INVALID"
        return (
            f"ValidationResult({status}, mse={self.mse:.2f}, "
            f"size={'match' if self.same_size else 'differ'})"
        )

    @property
    def status(self) -> str:
        """Distinguish identical pixels from differences allowed by the threshold."""
        if not self.valid or not self.same_size:
            return "FAILED"
        if self.mse > 0:
            return "WITHIN TOLERANCE (PIXELS DIFFER)"
        return "PASSED"

    def summary(self) -> str:
        """Return detailed summary string."""
        psnr = f"{self.psnr:.1f} dB"
        if np.isinf(self.psnr):
            psnr = "inf (identical)" if self.same_size else "inf (matching overlap)"
        lines = [
            f"Reproducibility Validation: {self.status}",
            f"  Dimensions: {self.size_original} vs {self.size_reproduced} "
            f"({'match' if self.same_size else 'DIFFER'})",
            f"  Pixel MSE: {self.mse:.2f}",
            f"  Max pixel diff: {self.max_diff:.1f}",
            f"  PSNR: {psnr}",
            f"  File size diff: {self.file_size_diff:+d} bytes",
        ]
        if not self.valid:
            lines.append(f"  Note: {self.message}")
        return "\n".join(lines)


def _pixel_divergence_message(mse: float, mse_threshold: float, diff: dict) -> str:
    """Actionable message for a same-size reproduction that diverges in pixels.

    States the MSE vs threshold, how much of the canvas changed, and where the
    change is concentrated (bounding box as % of the figure) so the cause is
    legible from the log instead of a bare "MSE exceeds threshold".
    """
    msg = (
        f"same image size but pixels differ: MSE ({mse:.2f}) exceeds threshold "
        f"({mse_threshold})"
    )
    frac = diff.get("diff_fraction")
    bbox = diff.get("diff_bbox")
    if frac is not None:
        msg += f"; {frac:.1%} of pixels changed"
    if bbox is not None:
        r0, r1, c0, c1 = bbox
        msg += (
            f", concentrated in rows {r0:.0%}-{r1:.0%} x cols {c0:.0%}-{c1:.0%} "
            f"(top-left origin)"
        )
    md = diff.get("max_diff")
    if md is not None and not np.isnan(md):
        msg += f"; max channel diff {md:.0f}/255"
    return msg


def _legend_font_mismatch(original, reproduced) -> Optional[str]:
    """Name a changed legend face even when it occupies few image pixels."""
    from matplotlib import font_manager

    for panel, (before, after) in enumerate(zip(original.flat, reproduced.flat), 1):
        if not (before.get_visible() and after.get_visible()):
            continue
        old, new = before.get_legend(), after.get_legend()
        if old is None or new is None or not (old.get_visible() and new.get_visible()):
            continue
        for left, right in zip(
            (old.get_title(), *old.get_texts()), (new.get_title(), *new.get_texts())
        ):
            label = left.get_text()
            if not label or label != right.get_text():
                continue
            if not (left.get_visible() and right.get_visible()):
                continue
            if left.get_usetex() or right.get_usetex():
                continue
            old_path = font_manager.findfont(left.get_fontproperties())
            new_path = font_manager.findfont(right.get_fontproperties())
            if old_path != new_path:
                old_face = font_manager.get_font(old_path)
                new_face = font_manager.get_font(new_path)
                return (
                    f"legend font mismatch on panel {panel} for {label!r}: "
                    f"{old_face.family_name} ({old_face.style_name}) vs "
                    f"{new_face.family_name} ({new_face.style_name})"
                )
    return None


def _axisbelow_mismatch(original, reproduced) -> Optional[str]:
    """Identify a changed axis stacking order when the render differs."""
    for panel, (before, after) in enumerate(zip(original.flat, reproduced.flat), 1):
        if not (
            before.get_visible()
            and after.get_visible()
            and before.axison
            and after.axison
        ):
            continue
        expected = before.get_axisbelow()
        observed = after.get_axisbelow()
        if expected != observed:
            return (
                f"set_axisbelow setting was not preserved on panel {panel}: "
                f"original {expected!r}, replay {observed!r}. "
                "Call set_axisbelow on the FigRecipe axes to record it."
            )
    return None


def validate_recipe(
    fig,
    recipe_path: Union[str, Path],
    mse_threshold: float = 100.0,
    dpi: int = 150,
    image_path: Union[str, Path, None] = None,
) -> ValidationResult:
    """Validate that a recipe can faithfully reproduce the original figure.

    Parameters
    ----------
    fig : RecordingFigure
        The original figure (with matplotlib figure accessible via fig.fig).
    recipe_path : str or Path
        Path to the saved recipe file.
    mse_threshold : float
        Maximum acceptable MSE for validation to pass (default: 100).
        Lower values require closer matches.
    dpi : int
        DPI for comparison images (default: 150).

    Returns
    -------
    ValidationResult
        Detailed comparison results.
    """
    import matplotlib.pyplot as plt

    # NB: these are siblings of figrecipe/, NOT siblings of figrecipe/_quality/.
    # Pre-#141 this file lived at figrecipe/_validator.py, so `from ._reproducer`
    # / `from ._utils._image_diff` resolved correctly. After the move into
    # _quality/, the original rename pass updated other files' references to
    # the moved modules but missed THIS file's internal relative imports back
    # to its (former) siblings. Bump one level.
    from .._host._project_files import recipe_files, remove_file, scratch_folder
    from .._reproducer import reproduce
    from .._reproducer._warnings import ReplayFailureWarning
    from .._serializer._clew import not_recording
    from .._utils._image_diff import compare_images
    from .._utils._write_image import scratch_png_encoding

    recipe_path = Path(recipe_path)

    with not_recording(), recipe_files(recipe_path), scratch_folder() as tmpdir:
        # Save original figure to temp image
        # Use the same saving approach for both to ensure consistent comparison
        original_path = tmpdir / "original.png"

        # Use RecordingFigure.savefig for original to ensure consistent
        # tick finalization and cropping behavior with reproduced figure
        # Both comparison images are scratch files, so they are encoded with
        # fast lossless PNG compression: identical pixels, less encode time.
        facecolor = getattr(getattr(fig, "record", None), "output_facecolor", None)
        with scratch_png_encoding():
            fig.savefig(
                original_path,
                save_recipe=False,
                dpi=dpi,
                verbose=False,
                facecolor=facecolor,
            )

        # Reproduce from recipe.
        #
        # Capture what replay complains about. When validation later fails, the
        # pixel diff can only say THAT the figure changed; these warnings say
        # WHY — e.g. "Failed to replay plot: 'range(0, 10)' is not a valid
        # format string", which names the offending call and is actionable,
        # where an MSE is not.
        #
        # They are RE-EMITTED rather than swallowed: `catch_warnings(record=True)`
        # stops them reaching the caller, and silently removing a signal while
        # adding a better one would be a net loss for anyone already watching
        # for them.
        with warnings.catch_warnings(record=True) as replay_record:
            warnings.simplefilter("always")
            reproduced_fig, _ = reproduce(recipe_path)
        # Filter by CATEGORY, not by message text. A replay pass also emits font
        # fallbacks, layout hints and overlap notices; quoting all of them as
        # "cause" would bury the real one — measured, the first draft of this
        # reported "cause: Font 'Arial' not found" above the actual failure.
        # Matching on the message prefix would work until someone rewords a
        # message; a category cannot drift.
        replay_warnings = tuple(
            str(entry.message)
            for entry in replay_record
            if issubclass(entry.category, ReplayFailureWarning)
        )
        for entry in replay_record:
            warnings.warn_explicit(
                entry.message,
                entry.category,
                entry.filename,
                entry.lineno,
            )

        # Save reproduced figure using same method as original
        reproduced_path = tmpdir / "reproduced.png"
        with scratch_png_encoding():
            reproduced_fig.savefig(
                reproduced_path, save_recipe=False, dpi=dpi, verbose=False
            )

        # Compare images
        diff = compare_images(original_path, reproduced_path)

        # Determine validity, with an ACTIONABLE message on failure: say whether
        # it's a size mismatch or a same-size pixel divergence, and for the latter
        # how much of the canvas changed + where (so the cause is obvious from the
        # log, not a bare "FAILED").
        mse = diff["mse"]
        legend_mismatch = (
            _legend_font_mismatch(fig, reproduced_fig) if mse > 0 else None
        )
        axisbelow_mismatch = (
            _axisbelow_mismatch(fig, reproduced_fig) if mse > 0 else None
        )
        if not diff["same_size"]:
            valid = False
            message = (
                f"image SIZE mismatch: original {diff['size1']} (HxW) vs "
                f"reproduced {diff['size2']} -- the reproduced figure has "
                f"different pixel dimensions (layout/figsize not reproduced)"
            )
        elif legend_mismatch:
            valid = False
            message = legend_mismatch
        elif axisbelow_mismatch:
            valid = False
            message = axisbelow_mismatch
        elif mse > mse_threshold:
            valid = False
            message = _pixel_divergence_message(mse, mse_threshold, diff)
        else:
            valid = True
            message = "Reproduction matches original within threshold"

        # A pixel diff can only report THAT the figure changed. Replay already
        # reported WHY while reproducing — e.g. "Failed to replay plot:
        # 'range(0, 10)' is not a valid format string" names the offending call
        # and is actionable, where "MSE 412.5, 1.9% of pixels" is not.
        #
        # The cause is attached to ``message`` rather than to the caller's
        # exception string, so every surface that already shows the message
        # gains it at once: the raised ValueError, the warning under
        # ``validate_error_level="warning"``, the logged ERROR line, and
        # ``summary()``. Composing it at the call site instead would have
        # improved exactly one of those and left the others uninformative.
        if not valid and replay_warnings:
            causes = "".join(f"\n  cause: {text}" for text in replay_warnings)
            message = f"{message}{causes}"

        # On FAILURE, persist the reproduced figure next to the saved one as
        # ``<stem>-not-reproduced.<ext>`` so the divergence is inspectable (the
        # whole point: see WHAT the recipe failed to reproduce). On success,
        # remove any stale artifact from a previous failing run so a green save
        # never leaves a misleading "-not-reproduced" file behind.
        not_reproduced_path = None
        if image_path is not None:
            p = Path(image_path)
            artifact = p.parent / f"{p.stem}-not-reproduced{p.suffix}"
            if not valid:
                try:
                    reproduced_fig.savefig(
                        artifact, save_recipe=False, dpi=dpi, verbose=False
                    )
                    not_reproduced_path = str(artifact)
                except Exception:
                    not_reproduced_path = None
            elif artifact.exists():
                try:
                    remove_file(artifact)
                except OSError:
                    pass

        # Close reproduced figure to prevent double display in notebooks. Use
        # .fig to get the underlying matplotlib Figure (reproduce() returns a
        # RecordingFigure).
        mpl_fig = (
            reproduced_fig.fig if hasattr(reproduced_fig, "fig") else reproduced_fig
        )
        plt.close(mpl_fig)

        return ValidationResult(
            valid=valid,
            mse=mse if not np.isnan(mse) else float("inf"),
            psnr=diff["psnr"],
            max_diff=diff["max_diff"]
            if not np.isnan(diff["max_diff"])
            else float("inf"),
            size_original=diff["size1"],
            size_reproduced=diff["size2"],
            same_size=diff["same_size"],
            file_size_diff=diff["file_size2"] - diff["file_size1"],
            message=message,
            not_reproduced_path=not_reproduced_path,
            replay_warnings=replay_warnings,
        )


def validate_on_save(
    fig,
    recipe_path: Union[str, Path],
    mse_threshold: float = 100.0,
    dpi: int = 150,
    raise_on_failure: bool = False,
    image_path: Union[str, Path, None] = None,
) -> Optional[ValidationResult]:
    """Validate recipe immediately after saving.

    Parameters
    ----------
    fig : RecordingFigure
        The original figure.
    recipe_path : str or Path
        Path where recipe was saved.
    mse_threshold : float
        Maximum acceptable MSE.
    dpi : int
        DPI for comparison.
    raise_on_failure : bool
        If True, raise ValueError when validation fails.
    image_path : str or Path, optional
        Path of the saved figure image. When given and validation fails, the
        reproduced figure is written beside it as ``<stem>-not-reproduced.<ext>``
        for inspection.

    Returns
    -------
    ValidationResult
        Validation results.

    Raises
    ------
    ValueError
        If raise_on_failure=True and validation fails.
    """
    result = validate_recipe(
        fig, recipe_path, mse_threshold, dpi, image_path=image_path
    )

    if raise_on_failure and not result.valid:
        raise ValueError(f"Recipe validation failed: {result.message}")

    return result
