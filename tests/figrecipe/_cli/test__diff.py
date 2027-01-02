"""Actual image comparison through the local and root JSON CLI options."""

import json

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.mark.parametrize("options", [
    ["--json", "diff"],
    ["diff", "--json"],
    ["--json", "diff", "--json"],
])
@pytest.mark.parametrize("changed", [False, True])
def test_diff_json_options_compare_real_pixels(tmp_path, options, changed):
    # Arrange
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    image = Image.new("RGB", (10, 10), "white")
    image.save(original)
    image.putpixel((0, 0), (255 * (not changed),) * 3)
    image.save(reproduced)
    # Act
    result = CliRunner().invoke(main, [*options, str(original), str(reproduced)])
    data = json.loads(result.stdout)
    # Assert
    assert (result.exit_code, data["mismatch_pixels"], data["total_pixels"], data["is_match"]) == (
        0, int(changed), 100, not changed,
    )


def test_diff_plain_output_is_readable(tmp_path):
    # Arrange
    path = tmp_path / "same.png"
    Image.new("RGB", (10, 10), "white").save(path)
    # Act
    result = CliRunner().invoke(main, ["diff", str(path), str(path)])
    # Assert
    assert (result.exit_code, "Comparison: MATCH" in result.stdout) == (0, True)


@pytest.fixture
def unequal_images(tmp_path):
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    with Image.new("RGB", (10, 10), "white") as image:
        image.save(original)
    with Image.new("RGB", (12, 10), "white") as image:
        image.paste("black", (10, 0, 12, 10))
        image.save(reproduced)
    return original, reproduced


@pytest.mark.parametrize(
    "options",
    [["--json", "diff"], ["diff", "--json"], ["--json", "diff", "--json"]],
)
def test_diff_json_does_not_match_unequal_sizes(unequal_images, options):
    # Arrange
    original, reproduced = unequal_images

    # Act
    result = CliRunner().invoke(main, [*options, str(original), str(reproduced)])
    data = json.loads(result.stdout)

    # Assert
    assert (
        result.exit_code,
        data["is_match"],
        data.get("original_size"),
        data.get("reproduced_size"),
        data["mismatch_pixels"],
        data["total_pixels"],
    ) == (0, False, [10, 10], [12, 10], 0, 100)


def test_diff_text_explains_unequal_sizes_and_overlap(unequal_images):
    # Arrange
    original, reproduced = unequal_images

    # Act
    result = CliRunner().invoke(main, ["diff", str(original), str(reproduced)])

    # Assert
    assert (
        result.exit_code,
        "Comparison: MISMATCH" in result.stdout,
        "original 10x10, reproduced 12x10" in result.stdout,
        "overlapping area" in result.stdout,
        "1.0000 (100 pixels)" in result.stdout,
    ) == (0, True, True, True, True)

@pytest.mark.parametrize(
    ("threshold", "exit_code", "is_match"),
    [(0, 1, False), (1, 0, True)],
)
def test_diff_can_fail_on_pixel_mismatch(tmp_path, threshold, exit_code, is_match):
    # Arrange
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    with Image.new("RGB", (10, 10), "black") as image:
        image.save(original)
        image.putpixel((0, 0), (1, 1, 1))
        image.save(reproduced)
    # Act
    result = CliRunner().invoke(
        main,
        [
            "diff",
            "--json",
            "--fail-on-mismatch",
            "--threshold",
            str(threshold),
            str(original),
            str(reproduced),
        ],
    )
    # Assert
    assert (
        result.exit_code,
        json.loads(result.stdout or "{}").get("is_match"),
    ) == (exit_code, is_match)


def test_diff_can_fail_on_size_mismatch(unequal_images):
    # Arrange
    original, reproduced = unequal_images
    # Act
    result = CliRunner().invoke(
        main, ["diff", "--fail-on-mismatch", str(original), str(reproduced)]
    )
    # Assert
    assert (result.exit_code, "Comparison: MISMATCH" in result.stdout) == (1, True)
