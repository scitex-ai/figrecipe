#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Background/content pixel mask used by the content-aware crop."""

import numpy as np

__all__ = ["differs_from_background"]


def differs_from_background(pixels, bg_color, tolerance: int = 10):
    """Return the HxW mask of pixels that differ from ``bg_color``.

    A pixel is content when any channel differs from the background by more
    than ``tolerance``. The result equals
    ``np.any(np.abs(pixels.astype(np.int16) - bg) > tolerance, axis=2)``; it is
    computed as a per-channel band test on the uint8 data instead, which makes
    no int16 copy of the whole image and is about ten times faster on a
    full-page raster.

    Parameters
    ----------
    pixels : ndarray, shape (H, W, C), dtype uint8
        Image channels to test (RGB, or the RGB part of RGBA).
    bg_color : array-like of C uint8 values
        Background colour.
    tolerance : int
        Largest per-channel difference still counted as background.
    """
    bg = np.asarray(bg_color).astype(np.int16)
    hi = np.minimum(bg + tolerance, 255).astype(np.uint8)
    lo = np.maximum(bg - tolerance, 0).astype(np.uint8)
    mask = np.zeros(pixels.shape[:2], dtype=bool)
    for c in range(pixels.shape[2]):
        channel = pixels[:, :, c]
        mask |= channel > hi[c]
        mask |= channel < lo[c]
    return mask


# EOF
