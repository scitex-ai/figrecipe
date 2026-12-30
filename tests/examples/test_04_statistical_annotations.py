"""Check the standalone statistical-annotations example and its recipe."""

import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLE = (
    Path(__file__).resolve().parents[2] / "examples" / "04_statistical_annotations.py"
)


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
def annotations_example(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("annotations")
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
    return completed, scratch / "04_statistical_annotations_out"


def test_example_saves_and_validates_without_duplicate_labels(annotations_example):
    # Arrange
    completed, output = annotations_example

    # Act
    log = completed.stdout + completed.stderr

    # Assert
    assert (
        completed.returncode,
        (output / "stat_annotations.png").is_file(),
        "Reproducibility Validation: PASSED" in log,
        "Figure-quality conflict" in log,
    ) == (0, True, True, False), log


def test_example_recipe_preserves_the_three_annotation_styles(annotations_example):
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr

    _, output = annotations_example
    figure, _ = fr.reproduce(output / "stat_annotations.yaml")

    # Act
    try:
        texts_by_panel = [
            sorted(text.get_text() for text in axis.texts) for axis in figure.fig.axes
        ]
    finally:
        plt.close(figure.fig)

    # Assert
    assert texts_by_panel == [
        ["*", "**", "**", "A"],
        [r"$\it{p}$ = 0.023", r"$\it{p}$ = 0.156", "B"],
        [r"*** ($\it{p}$ < 0.001)", "C"],
    ]


def test_example_recipe_preserves_the_synthetic_demo_caption(annotations_example):
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr

    _, output = annotations_example
    figure, _ = fr.reproduce(output / "stat_annotations.yaml")

    # Act
    caption = figure.caption or ""
    plt.close(figure.fig)

    # Assert
    assert "Synthetic examples of statistical annotation styles" in caption
