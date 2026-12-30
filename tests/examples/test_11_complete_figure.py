"""Check the complete figure example and its manuscript output."""

import re
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "11_complete_figure.py"


def test_example_file_exists_on_disk():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    actually_exists = target.exists()
    # Assert
    assert actually_exists, f"missing example: {target}"


def test_example_compiles_under_py_compile(tmp_path):
    # Arrange
    # Arrange
    # Act
    # Assert
    target = tmp_path / EXAMPLE.name
    copyfile(EXAMPLE, target)
    # Act
    completed = subprocess.run(
        [sys.executable, "-m", "py_compile", str(target)],
        check=False,
        capture_output=True,
    )
    # Assert
    assert completed.returncode == 0, completed.stderr.decode(errors="replace")


@pytest.fixture(scope="module")
def complete_figure_example(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("complete_figure")
    script = scratch / EXAMPLE.name
    copyfile(EXAMPLE, script)
    code = """
import runpy
import sys

sys.modules["scitex"] = None
sys.argv[:] = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
    completed = subprocess.run(
        [sys.executable, "-c", code, str(script)],
        cwd=scratch,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return completed, scratch / "11_complete_figure_out"


def test_complete_example_writes_validated_outputs_without_scitex(
    complete_figure_example,
):
    # Arrange
    completed, output = complete_figure_example
    log = completed.stdout + completed.stderr

    # Act
    generated = {path.name for path in output.glob("*")}

    # Assert
    assert (
        completed.returncode,
        {
            "panel_a.yaml",
            "panel_b.yaml",
            "panel_c.yaml",
            "complete_figure.yaml",
            "complete_figure.png",
            "complete_figure.pdf",
        }
        <= generated,
        log.count("Reproducibility Validation: PASSED"),
        "may be clipped" in log,
        "Figure-quality conflict" in log or "exceeds inner height" in log,
        any("_FAILED" in name for name in generated),
    ) == (0, True, 4, False, False, False), log


def test_complete_example_exports_two_column_pdf(complete_figure_example):
    # Arrange
    _, output = complete_figure_example
    pdf = (output / "complete_figure.pdf").read_bytes()

    # Act
    media_box = re.search(rb"/MediaBox\s*\[\s*([^\]]+)\]", pdf)[1].split()

    # Assert
    assert tuple(map(float, media_box)) == pytest.approx(
        (0, 0, 180 / 25.4 * 72, 105 / 25.4 * 72)
    )


def test_complete_example_replays_plots_diagram_and_panel_labels(
    complete_figure_example,
):
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr

    _, output = complete_figure_example
    figure, _ = fr.reproduce(output / "complete_figure.yaml")

    # Act
    try:
        axes = figure.fig.axes
        panel_labels = [
            [
                text.get_text()
                for text in axis.texts
                if text.get_text() in {"A", "B", "C"}
            ]
            for axis in axes
        ]
        diagram_labels = {text.get_text() for text in axes[2].texts}
    finally:
        plt.close(figure.fig)

    # Assert
    assert (
        panel_labels,
        len(axes[0].lines),
        len(axes[1].patches),
        {"Raw EEG", "Clean", "Features", "Classify", "Results"} <= diagram_labels,
        "synthetic" in figure.caption.lower(),
    ) == ([["A"], ["B"], ["C"]], 2, 4, True, True)
