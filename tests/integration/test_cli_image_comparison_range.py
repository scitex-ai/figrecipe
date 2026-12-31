"""Threshold contract shared by the image comparison commands."""

import json

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.fixture
def comparison_images(tmp_path):
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    with Image.new("RGB", (10, 10), "white") as image:
        image.save(original)
        image.putpixel((0, 0), (0, 0, 0))
        image.save(reproduced)
    return original, reproduced


@pytest.mark.parametrize("command", ["diff", "show-hitmap"])
@pytest.mark.parametrize("threshold", [-1, 256])
def test_comparison_commands_reject_out_of_range_threshold(
    comparison_images, command, threshold
):
    # Arrange
    original, reproduced = comparison_images
    output = original.with_stem(f"{original.stem}_hitmap")
    args = [
        "--json",
        command,
        str(original),
        str(reproduced),
        "--threshold",
        str(threshold),
    ]

    # Act
    result = CliRunner().invoke(main, args)

    # Assert
    assert (
        result.exit_code,
        result.output.lstrip().startswith("{"),
        "Invalid value for '--threshold'" in result.output,
        "0<=x<=255" in result.output,
        output.exists(),
    ) == (2, False, True, True, False)


@pytest.mark.parametrize("threshold,mismatches", [(0, 1), (255, 0)])
def test_diff_accepts_both_threshold_endpoints(
    comparison_images, threshold, mismatches
):
    # Arrange
    original, reproduced = comparison_images
    args = [
        "diff",
        str(original),
        str(reproduced),
        "--threshold",
        str(threshold),
        "--json",
    ]

    # Act
    result = CliRunner().invoke(main, args)
    data = json.loads(result.stdout)

    # Assert
    assert (result.exit_code, data["mismatch_pixels"], data["is_match"]) == (
        0,
        mismatches,
        mismatches == 0,
    )


@pytest.mark.parametrize(
    "threshold,mismatches,pixel", [(0, 1, (255, 0, 0)), (255, 0, (0, 200, 0))]
)
def test_hitmap_accepts_both_threshold_endpoints(
    comparison_images, threshold, mismatches, pixel
):
    # Arrange
    original, reproduced = comparison_images
    args = [
        "show-hitmap",
        str(original),
        str(reproduced),
        "--threshold",
        str(threshold),
        "--mode",
        "binary",
        "--no-bbox",
        "--json",
    ]

    # Act
    result = CliRunner().invoke(main, args)
    data = json.loads(result.stdout)
    with Image.open(data["output"]) as hitmap:
        color = hitmap.getpixel((0, 0))

    # Assert
    assert (result.exit_code, data["stats"]["mismatch_pixels"], color) == (
        0,
        mismatches,
        pixel,
    )
