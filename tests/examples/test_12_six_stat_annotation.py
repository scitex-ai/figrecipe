"""Run the public six-stat example and verify the saved figure."""

import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "12_six_stat_annotation.py"


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    workdir = tmp_path_factory.mktemp("newcomer")
    completed = subprocess.run(
        [sys.executable, str(EXAMPLE)],
        cwd=workdir,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    return workdir / "12_six_stat_annotation_out"


def test_recipe_explicitly_reports_independent_synthetic_samples(output):
    # Arrange
    recipe_path = output / "synthetic_six_stat_annotation.yaml"
    expected = ("Synthetic data", "60 observations", "600 paired observations")

    # Act
    recipe = recipe_path.read_text(encoding="utf-8")

    # Assert
    assert all(text in recipe for text in expected) and "patients" not in recipe


def test_replay_matches_original_pixels(output, tmp_path):
    # Arrange
    stem = output / "synthetic_six_stat_annotation"
    replay = tmp_path / "replayed.png"

    # Act
    subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "reproduce",
            str(stem.with_suffix(".yaml")),
            "-o",
            str(replay),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    with Image.open(stem.with_suffix(".png")) as original, Image.open(replay) as result:
        original_image = (original.size, original.mode, original.tobytes())
        replayed_image = (result.size, result.mode, result.tobytes())

    # Assert
    assert replayed_image == original_image
