#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Background color and content detection for raster crops."""

from collections import Counter

import numpy as np

__all__ = ["corner_background", "differs_from_background"]


def corner_background(img):
    """Infer a fill color for newly added margin pixels."""
    transparency = img.info.get("transparency")
    if img.mode == "P" and isinstance(transparency, int):
        return transparency
    if img.mode == "P" and isinstance(transparency, bytes) and 0 in transparency:
        return transparency.index(0)
    width, height = img.size
    corners = []
    for x, y in [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]:
        with img.crop((x, y, x + 1, y + 1)) as pixel:
            corners.append(np.array(pixel)[0, 0])
    if img.mode == "P":
        # A median could select an unrelated palette entry.
        return int(Counter(corners).most_common(1)[0][0])
    median = np.median(corners, axis=0)
    if img.mode in ("LA", "RGBA") and img.getextrema()[-1][0] < 255:
        # Corners covered by content must not make the new margin visible.
        median[-1] = 0
    if np.ndim(median) == 0:
        return int(median)
    return tuple(int(value) for value in median.astype(np.uint8))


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
