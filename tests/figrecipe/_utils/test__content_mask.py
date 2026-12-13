"""differs_from_background equals the int16 reference formula it replaced."""

import numpy as np
import pytest


def _reference(pixels, bg, tolerance=10):
    diff = np.abs(pixels.astype(np.int16) - np.asarray(bg).astype(np.int16))
    return np.any(diff > tolerance, axis=2)


def _image(bg, channels=3, seed=0):
    """Background-filled image with random content and near-background noise."""
    rng = np.random.default_rng(seed)
    bg = np.asarray(bg, dtype=np.uint8)
    img = np.empty((120, 90, channels), dtype=np.uint8)
    img[:] = bg
    content = rng.random(img.shape[:2]) < 0.1
    img[content] = rng.integers(0, 256, size=(content.sum(), channels), dtype=np.uint8)
    # Pixels within +-12 of the background straddle the tolerance boundary.
    near = rng.random(img.shape[:2]) < 0.2
    jitter = rng.integers(-12, 13, size=(near.sum(), channels))
    img[near] = np.clip(bg.astype(int) + jitter, 0, 255).astype(np.uint8)
    return img


@pytest.mark.parametrize(
    "bg",
    [(255, 255, 255), (0, 0, 0), (5, 250, 128), (10, 245, 10), (128, 128, 128)],
)
def test_mask_equals_the_int16_reference(bg):
    # Arrange
    from figrecipe._utils._content_mask import differs_from_background

    img = _image(bg)
    # Act
    mask = differs_from_background(img, np.asarray(bg, dtype=np.uint8))
    # Assert
    assert np.array_equal(mask, _reference(img, bg))


def test_mask_handles_four_channels():
    # Arrange
    from figrecipe._utils._content_mask import differs_from_background

    bg = (250, 250, 250, 255)
    img = _image(bg, channels=4, seed=1)
    # Act
    mask = differs_from_background(img, np.asarray(bg, dtype=np.uint8))
    # Assert
    assert np.array_equal(mask, _reference(img, bg))


def test_find_content_area_locates_a_drawn_box():
    # Arrange: a white canvas with one dark rectangle
    from PIL import Image

    from figrecipe._utils._crop import find_content_area

    arr = np.full((80, 100, 3), 255, dtype=np.uint8)
    arr[20:41, 30:71] = (10, 20, 30)
    # Act
    box = find_content_area(Image.fromarray(arr))
    # Assert: (left, upper, right, lower), right/lower exclusive
    assert tuple(int(v) for v in box) == (30, 20, 71, 41)
