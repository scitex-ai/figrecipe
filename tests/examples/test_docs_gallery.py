"""Run selected Plot Gallery snippets using their advertised entry points."""

import re
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import numpy as np
import pytest
import yaml

import figrecipe as fr

GALLERY = Path(__file__).resolve().parents[2] / "docs" / "sphinx" / "gallery.rst"


def _snippet(section, language):
    start = GALLERY.read_text(encoding="utf-8").split(f"\n{section}\n", 1)[1]
    block = re.search(rf"\.\. code-block:: {language}\n\n((?:   [^\n]*\n|\n)+)", start)
    return dedent(block.group(1))


def _plot_spec(section, cwd):
    spec = cwd / "spec.yaml"
    spec.write_text(_snippet(section, "yaml"), encoding="utf-8")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "plot",
            "spec.yaml",
            "-o",
            "figure.png",
            "--save-recipe",
        ],
        cwd=cwd,
        check=True,
        capture_output=True,
    )
    return fr.reproduce(cwd / "figure.yaml")


@pytest.mark.parametrize(
    ("section", "filename", "label"),
    [
        ("Heatmap / Imshow", "heatmap", "Value (a.u.)"),
        ("Contour Plot", "contour", "Field value (a.u.)"),
    ],
)
def test_gallery_python_example_replays_its_colorbar(
    tmp_path, section, filename, label
):
    # Arrange
    script = _snippet(section, "python")
    # Act
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, check=True)
    replay, _ = fr.reproduce(tmp_path / f"{filename}.yaml")
    # Assert
    assert len(replay.fig.axes) == 2 and replay.fig.axes[1].get_ylabel() == label


def test_gallery_line_yaml_sets_physical_dimensions(tmp_path):
    # Arrange
    section = "Line Plot"

    # Act
    _, axes = _plot_spec(section, tmp_path)
    recipe = yaml.safe_load((tmp_path / "figure.yaml").read_text(encoding="utf-8"))
    layout = recipe["figure"]["mm_layout"]

    # Assert
    assert (
        layout["axes_width_mm"],
        layout["axes_height_mm"],
        axes.lines[0].get_ydata().tolist(),
    ) == (80, 50, [0, 1, 4, 9, 16, 25])


def test_gallery_csv_example_plots_the_named_columns(tmp_path):
    # Arrange
    (tmp_path / "experiment_data.csv").write_text(
        _snippet("CSV Column Workflow", "text"), encoding="utf-8"
    )
    # Act
    _, axes = _plot_spec("CSV Column Workflow", tmp_path)
    # Assert
    assert np.array_equal(
        axes.collections[0].get_offsets(), [[0, 1], [1, 3], [2, 5], [3, 4]]
    )


def test_gallery_statistical_example_marks_two_drawn_groups(tmp_path):
    # Arrange
    section = "Statistical Annotations"
    # Act
    _, axes = _plot_spec(section, tmp_path)
    # Assert
    assert (
        len(axes.patches),
        any("0.003" in label.get_text() for label in axes.texts),
    ) == (2, True)
