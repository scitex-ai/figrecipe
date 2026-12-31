"""Run the public diagram gallery from a fresh working directory."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "09_diagram.py"


@pytest.fixture(scope="module")
def gallery_output(tmp_path_factory):
    workdir = tmp_path_factory.mktemp("diagram_gallery")
    script = shutil.copyfile(EXAMPLE, workdir / EXAMPLE.name)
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
