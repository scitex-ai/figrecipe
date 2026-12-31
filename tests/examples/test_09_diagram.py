"""Run the public diagram gallery from a fresh working directory."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageStat

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
EXAMPLE = EXAMPLES / "09_diagram.py"


@pytest.fixture(scope="module")
def gallery_output(tmp_path_factory):
    workdir = tmp_path_factory.mktemp("diagram_gallery")
    (workdir / "examples").mkdir()
    script = Path("examples") / EXAMPLE.name
    shutil.copyfile(EXAMPLE, workdir / script)
    completed = subprocess.run(
        [sys.executable, str(script)],
        cwd=workdir,
        env={**os.environ, "SCITEX_SESSION_OUT_DIR": str(workdir / "session")},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    return workdir / "09_diagram_out"


def test_readme_shows_the_documented_command_outputs(gallery_output):
    # Arrange
    readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    command_documented = "\npython examples/09_diagram.py\n" in readme
    links = re.findall(r'src="([^"]+/quickstart_diagram_(?:lr|tb)\.png)"', readme)
    matches = []

    # Act
    for link in links:
        output_name = Path(link).name.removeprefix("quickstart_")
        with (
            Image.open(EXAMPLES / link) as preview,
            Image.open(gallery_output / output_name) as rendered,
        ):
            same_aspect = preview.width / preview.height == pytest.approx(
                rendered.width / rendered.height, rel=0.03
            )
            # Downsample for comparison to absorb platform font rasterization.
            preview_pixels = preview.convert("RGB").resize(
                (256, 256), Image.Resampling.BOX
            )
            rendered_pixels = rendered.convert("RGB").resize(
                (256, 256), Image.Resampling.BOX
            )
            difference = ImageChops.difference(preview_pixels, rendered_pixels)
            matches.append(
                (output_name, same_aspect, max(ImageStat.Stat(difference).mean) < 4)
            )

    # Assert
    assert (command_documented, sorted(matches)) == (
        True,
        [("diagram_lr.png", True, True), ("diagram_tb.png", True, True)],
    )


def test_example_saves_documented_images_and_recipes(gallery_output):
    # Arrange
    names = {"diagram_lr", "diagram_tb", "roundtrip", "recipe", "reproduced"}
    # Act
    saved = {path.name for path in gallery_output.glob("*") if path.is_file()}
    # Assert
    assert {f"{name}.{ext}" for name in names for ext in ("png", "yaml")} <= saved


@pytest.mark.parametrize(
    ("name", "landscape"), [("diagram_lr", True), ("diagram_tb", False)]
)
def test_layout_has_expected_orientation(gallery_output, name, landscape):
    # Arrange
    path = gallery_output / f"{name}.png"
    # Act
    with Image.open(path) as image:
        is_landscape = image.width > image.height
    # Assert
    assert is_landscape is landscape


@pytest.mark.parametrize(
    ("original", "replay"), [("diagram_lr", "roundtrip"), ("recipe", "reproduced")]
)
def test_replay_matches_original(gallery_output, original, replay):
    # Arrange
    path = gallery_output / f"{original}.png"
    # Act
    replayed = (gallery_output / f"{replay}.png").read_bytes()
    # Assert
    assert replayed == path.read_bytes()


@pytest.mark.parametrize("name", ["diagram_lr", "diagram_tb"])
def test_cli_replays_layout_from_a_fresh_process(gallery_output, name):
    # Arrange
    recipe = gallery_output / f"{name}.yaml"
    replayed = gallery_output / f"cli_{name}.png"
    # Act
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "reproduce",
            str(recipe),
            "-o",
            str(replayed),
        ],
        cwd=gallery_output.parent,
        capture_output=True,
        text=True,
        timeout=60,
    )
    # Assert
    assert (
        completed.returncode == 0
        and replayed.read_bytes() == recipe.with_suffix(".png").read_bytes()
    ), completed.stderr
