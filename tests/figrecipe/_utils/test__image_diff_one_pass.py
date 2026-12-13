"""compare_images computes one shared difference; its results must not change."""

import math

import numpy as np
import pytest


def _reference_stats(img1, img2, size_tolerance=2):
    """The per-statistic float64 computation compare_images used before."""
    from figrecipe._utils._image_diff import _diff_region, compute_diff

    same = img1.shape == img2.shape
    h = min(img1.shape[0], img2.shape[0])
    w = min(img1.shape[1], img2.shape[1])
    close = (
        abs(img1.shape[0] - img2.shape[0]) <= size_tolerance
        and abs(img1.shape[1] - img2.shape[1]) <= size_tolerance
    )
    if same or close:
        a, b = img1[:h, :w], img2[:h, :w]
        mse, _ = compute_diff(a, b)
        max_diff = np.max(np.abs(a.astype(float) - b.astype(float)))
    else:
        mse = max_diff = float("nan")
    fraction, bbox = _diff_region(img1, img2)
    return [float(mse), float(max_diff), fraction, bbox]


def _pair(kind):
    rng = np.random.default_rng(3)
    a = np.full((90, 120, 3), 255, dtype=np.uint8)
    a[10:60, 20:90] = rng.integers(0, 256, size=(50, 70, 3), dtype=np.uint8)
    b = a.copy()
    if kind == "identical":
        return a, b
    if kind == "jitter":
        noise = rng.integers(-3, 4, size=b.shape)
        return a, np.clip(b.astype(int) + noise, 0, 255).astype(np.uint8)
    if kind == "changed":
        b[30:50, 40:70] = 0
        return a, b
    if kind == "near_size":
        return a, np.ascontiguousarray(b[:-2, :-1])
    return a, np.ascontiguousarray(b[:-30, :])  # "far_size"


def _same(x, y):
    if isinstance(x, float) and isinstance(y, float) and math.isnan(x):
        return math.isnan(y)
    return x == y


def _write_pair(tmp_path, kind):
    from PIL import Image

    a, b = _pair(kind)
    p1, p2 = tmp_path / "a.png", tmp_path / "b.png"
    Image.fromarray(a).save(p1)
    Image.fromarray(b).save(p2)
    return a, b, p1, p2


@pytest.mark.parametrize(
    "kind", ["identical", "jitter", "changed", "near_size", "far_size"]
)
def test_compare_images_matches_the_float64_reference(tmp_path, kind):
    # Arrange
    from figrecipe._utils._image_diff import compare_images

    a, b, p1, p2 = _write_pair(tmp_path, kind)
    ref = _reference_stats(a, b)
    # Act
    got = compare_images(p1, p2)
    # Assert
    stats = [got["mse"], got["max_diff"], got["diff_fraction"], got["diff_bbox"]]
    assert all(_same(x, y) for x, y in zip(stats, ref))


def test_compare_images_writes_the_same_diff_image(tmp_path):
    # Arrange
    from PIL import Image

    from figrecipe._utils._image_diff import compare_images, compute_diff

    a, b, p1, p2 = _write_pair(tmp_path, "changed")
    out = tmp_path / "diff.png"
    # Act
    compare_images(p1, p2, diff_path=out)
    # Assert
    assert np.array_equal(np.array(Image.open(out)), compute_diff(a, b)[1])
