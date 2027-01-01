#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standalone validation implementation."""

from pathlib import Path
from typing import Union

import numpy as np

from .._host._project_files import recipe_files, scratch_folder
from .._quality._validator import ValidationResult
from .._reproducer._warnings import capture_replay_failures
from .._serializer._clew import not_recording
from .._utils._image_diff import compare_images


def check_mse_threshold(value: float) -> None:
    """Require a finite threshold that represents a valid MSE."""
    if not 0 <= value < float("inf"):
        raise ValueError("Use a finite, non-negative MSE threshold.")


def validate_recipe(
    path: Union[str, Path],
    mse_threshold: float = 100.0,
) -> ValidationResult:
    """Check that two replays of a saved recipe agree.

    It does not compare with the original figure; `save` does that.

    Standalone validation compares two renders of the recipe.
    A skipped recorded operation fails validation even if both partial renders agree.

    Parameters
    ----------
    path : str or Path
        Path to a .yaml or .yml recipe, an unpacked bundle containing a recipe,
        a ZIP containing a YAML recipe or replayable spec.json, or an image
        with a same-name YAML recipe beside it.
    mse_threshold : float
        Finite, non-negative maximum MSE for validation to pass (default: 100).

    Returns
    -------
    ValidationResult
        Detailed comparison results.
    """
    check_mse_threshold(mse_threshold)

    import matplotlib.pyplot as plt

    from ._public import reproduce

    with not_recording(), recipe_files(path) as recipe_path, scratch_folder() as tmpdir:
        images = (tmpdir / "render1.png", tmpdir / "render2.png")
        with capture_replay_failures() as failures:
            for image in images:
                fig, _ = reproduce(recipe_path)
                try:
                    fig.savefig(image, dpi=150, save_recipe=False)
                finally:
                    plt.close(fig.fig)

        diff = compare_images(*images)
        replay_warnings = tuple(dict.fromkeys(failures))
        mse = diff["mse"]
        if replay_warnings:
            valid = False
            message = f"Replay was incomplete: {replay_warnings[0]}"
        elif not diff["same_size"]:
            valid = False
            message = f"Image dimensions differ: {diff['size1']} vs {diff['size2']}"
        elif mse > mse_threshold:
            valid = False
            message = f"MSE ({mse:.2f}) exceeds threshold ({mse_threshold})"
        else:
            valid = True
            message = "Recipe produces consistent output"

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
            replay_warnings=replay_warnings,
        )


__all__ = ["validate_recipe"]

# EOF
