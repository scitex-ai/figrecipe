#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Background color and content detection for raster crops."""

from collections import Counter

import numpy as np

__all__ = ["corner_background", "differs_from_background"]


def corner_background(img):
    """Infer a fill color for newly added margin pixels."""
    width, height = img.size
    corners = []
    palette_colors = []
    for x, y in [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]:
        with img.crop((x, y, x + 1, y + 1)) as pixel:
            corners.append(np.array(pixel)[0, 0])
            if img.mode == "P":
                with pixel.convert("RGBA") as rgba:
                    palette_colors.append(rgba.getpixel((0, 0)))
    alpha_corners = palette_colors or (corners if img.mode in ("LA", "RGBA") else [])
    alphas = [pixel[-1] for pixel in alpha_corners]
    clear_count = alphas.count(0)
    # A binary-alpha boundary may leave just one corner clear. If partial
    # alpha is present, a lone clear corner does not override the background.
    keep_clear = clear_count >= 2 or (
        clear_count == 1 and all(alpha in (0, 255) for alpha in alphas)
    )
    if img.mode == "P":
        counts = Counter(
            color for color in palette_colors if not keep_clear or color[-1] == 0
        )
        color = max(counts, key=lambda color: (counts[color], color[-1] == 0))
        indices = sorted(i for i, rgba in zip(corners, palette_colors) if rgba == color)
        # Choose an observed index even when multiple entries render identically.
        return int(indices[(len(indices) - 1) // 2])
    median = np.median(corners, axis=0)
    if keep_clear:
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
