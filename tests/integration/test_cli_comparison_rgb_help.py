"""RGB and transparency behavior of both image comparison commands."""

import json

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.mark.parametrize("command", ["diff", "show-hitmap"])
def test_comparison_help_explains_rgb_and_alpha(command):
    # Arrange
    runner = CliRunner()

    # Act
    result = runner.invoke(main, [command, "--help"])
    help_text = " ".join(result.stdout.split())

    # Assert
    assert (
        result.exit_code,
        "mean absolute difference across the three RGB channels" in help_text,
        "Alpha (transparency) is ignored." in help_text,
        "same background" in help_text,
    ) == (0, True, True, True)


@pytest.mark.parametrize("command", ["diff", "show-hitmap"])
@pytest.mark.parametrize(("threshold", "mismatches"), [(29, 1), (30, 0)])
def test_rgba_comparison_averages_only_rgb(tmp_path, command, threshold, mismatches):
    # Arrange
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    with Image.new("RGBA", (2, 1), (0, 0, 0, 0)) as image:
        image.save(original)
        image.putpixel((0, 0), (0, 0, 0, 255))
        image.putpixel((1, 0), (90, 0, 0, 0))
        image.save(reproduced)

    # Act
    result = CliRunner().invoke(
        main,
        [
            command,
            str(original),
            str(reproduced),
            "--json",
            "--threshold",
            str(threshold),
        ],
    )
    data = json.loads(result.stdout)
    stats = data.get("stats", data)

    # Assert
    assert (result.exit_code, stats["mismatch_pixels"], stats["max_diff"]) == (
        0,
        mismatches,
        30,
    )
