"""Heatmap colors distinguish mismatches from thresholded matches."""

import json

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.mark.parametrize(
    ("threshold", "mismatches", "matches_zero"),
    [(0, 120, (False, False)), (30, 60, (True, False)), (255, 0, (True, True))],
)
def test_heatmap_colors_respect_threshold(
    tmp_path, threshold, mismatches, matches_zero
):
    # Arrange
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    output = tmp_path / "heatmap.png"
    with Image.new("RGB", (15, 12)) as image:
        image.save(original)
        image.paste((30, 30, 30), (5, 0, 10, 12))
        image.paste((120, 120, 120), (10, 0, 15, 12))
        image.save(reproduced)

    # Act
    result = CliRunner().invoke(
        main,
        [
            "show-hitmap",
            str(original),
            str(reproduced),
            "--mode",
            "heatmap",
            "--no-bbox",
            "--threshold",
            str(threshold),
            "--json",
            "-o",
            str(output),
        ],
    )
    stats = json.loads(result.stdout)["stats"]
    with Image.open(output) as image:
        zero_color = image.getpixel((2, 6))
        colors_match = tuple(image.getpixel((x, 6)) == zero_color for x in (7, 12))

    # Assert
    assert (
        result.exit_code,
        stats["mismatch_pixels"],
        stats["max_diff"],
        colors_match,
    ) == (0, mismatches, 120, matches_zero)
