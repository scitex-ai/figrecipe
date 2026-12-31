"""Check that both style examples run and save their intended styling."""

import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
EXAMPLE = EXAMPLES / "06_style_switching.py"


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


@pytest.fixture(scope="module", params=["05_style_anatomy", "06_style_switching"])
def style_example(request, tmp_path_factory):
    name = request.param
    scratch = tmp_path_factory.mktemp(name)
    script = scratch / f"{name}.py"
    copyfile(EXAMPLES / script.name, script)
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
        timeout=45,
    )
    return name, completed, scratch / f"{name}_out"


def test_style_examples_run_and_validate_with_figrecipe_only(style_example):
    # Arrange
    name, completed, output = style_example
    stems = (
        ["scitex_anatomy"]
        if name == "05_style_anatomy"
        else ["plot_scitex", "plot_matplotlib"]
    )

    # Act
    log = completed.stdout + completed.stderr
    files = [
        output / f"{stem}.{suffix}" for stem in stems for suffix in ("png", "yaml")
    ]

    # Assert
    assert (
        completed.returncode,
        log.count("Reproducibility Validation: PASSED"),
        all(path.is_file() for path in files),
    ) == (0, len(stems), True), log


def test_style_examples_keep_style_settings_after_replay(style_example):
    # Arrange
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    import numpy as np

    import figrecipe as fr

    name, _, output = style_example
    stems = (
        ["scitex_anatomy"]
        if name == "05_style_anatomy"
        else ["plot_scitex", "plot_matplotlib"]
    )

    # Act
    axes = []
    for stem in stems:
        figure, _ = fr.reproduce(output / f"{stem}.yaml")
        axes.append(figure.fig.axes[0])
        plt.close(figure.fig)
    scitex = axes[0]

    # Assert
    if len(axes) == 1:
        extra = {"Trace", "Marker"} <= {label.get_text() for label in scitex.texts}
    else:
        vanilla = axes[1]
        extra = (
            vanilla.xaxis.label.get_fontsize() == mpl.rcParamsDefault["font.size"]
            and vanilla.spines["top"].get_visible()
            and len(scitex.lines) == len(vanilla.lines) == 1
            and np.array_equal(
                scitex.lines[0].get_xydata(), vanilla.lines[0].get_xydata()
            )
        )
    assert (
        scitex.title.get_fontsize(),
        scitex.xaxis.label.get_fontsize(),
        scitex.spines["top"].get_visible(),
        extra,
    ) == (8, 7, False, True)
