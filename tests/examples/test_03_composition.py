"""Check the runnable composition example and its manuscript output."""

import re
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "03_composition.py"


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
def composition_example(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("composition")
    script = scratch / EXAMPLE.name
    copyfile(EXAMPLE, script)
    code = (
        "import runpy, sys; "
        "sys.argv[:] = sys.argv[1:]; "
        "runpy.run_path(sys.argv[0], run_name='__main__'); "
        "assert 'scitex' not in sys.modules"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code, str(script)],
        cwd=scratch,
        capture_output=True,
        text=True,
    )
    return completed, scratch / "03_composition_out"


def test_composition_example_runs_with_core_dependencies(composition_example):
    # Arrange
    completed, output = composition_example

    # Act
    generated = {path.name for path in output.glob("*")}

    # Assert
    assert (
        completed.returncode,
        {"composed_tiled.png", "composed_freeform.png", "composed_freeform.pdf"}
        <= generated,
        "may be clipped" in completed.stderr,
        "Figure-quality conflict" in completed.stderr,
        "axis_range_alignment" in completed.stderr,
    ) == (0, True, False, False, False), completed.stdout + completed.stderr


def test_composition_example_exports_a_column_width_pdf(composition_example):
    # Arrange
    _, output = composition_example
    pdf = (output / "composed_freeform.pdf").read_bytes()

    # Act
    media_box = re.search(rb"/MediaBox\s*\[\s*([^\]]+)\]", pdf)[1].split()

    # Assert
    assert tuple(map(float, media_box)) == pytest.approx(
        (0, 0, 85 / 25.4 * 72, 42 / 25.4 * 72)
    )


def test_composition_example_replays_both_panel_letters_inside_page(
    composition_example,
):
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr

    _, output = composition_example
    figure, _ = fr.reproduce(output / "composed_freeform.yaml")

    # Act
    try:
        raw = figure.fig
        raw.canvas.draw()
        renderer = raw.canvas.get_renderer()
        labels = {}
        for axis in raw.axes:
            for text in axis.texts:
                box = text.get_window_extent(renderer)
                labels[text.get_text()] = (
                    0 < box.x0 < box.x1 < raw.bbox.width
                    and 0 < box.y0 < box.y1 < raw.bbox.height
                )
    finally:
        plt.close(figure.fig)

    # Assert
    assert labels == {"A": True, "B": True}
