"""Exercise the standalone CSV workflow and its saved spec and recipes."""

import json
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "07_csv_workflow.py"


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
def csv_example(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("csv_example")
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
    return completed, scratch / "07_csv_workflow_out"


def test_example_runs_without_importing_scitex(csv_example):
    # Arrange
    completed, output = csv_example
    expected = {
        "experiment_data.csv",
        "csv_workflow_spec.json",
        "csv_workflow_demo.png",
        "csv_workflow_demo.yaml",
        "python_api_demo.png",
        "python_api_demo.yaml",
    }

    # Act
    outputs = {entry.name for entry in output.glob("*")}

    # Assert
    assert (completed.returncode, expected <= outputs) == (
        0,
        True,
    ), completed.stdout + completed.stderr


def test_example_spec_can_be_reused_from_a_different_directory(csv_example):
    # Arrange
    _, output = csv_example
    spec_path = output / "csv_workflow_spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    new_plot = output.parent / "rerun.png"

    # Act
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "plot",
            str(spec_path),
            "-o",
            str(new_plot),
        ],
        cwd=output.parent,
        capture_output=True,
        text=True,
    )

    # Assert
    assert (
        {plot["data_file"] for plot in spec["plots"]},
        completed.returncode,
        new_plot.is_file(),
    ) == ({"experiment_data.csv"}, 0, True), completed.stdout + completed.stderr


@pytest.mark.parametrize("stem", ["csv_workflow_demo", "python_api_demo"])
def test_example_recipe_replays_values_from_the_input_csv(csv_example, stem):
    # Arrange
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    import figrecipe as fr

    _, output = csv_example
    expected = pd.read_csv(output / "experiment_data.csv")

    # Act
    figure, axis = fr.reproduce(output / f"{stem}.yaml")
    try:
        raw = axis.ax
        scatter = np.asarray(raw.collections[0].get_offsets())
        line = raw.lines[0].get_xydata()
    finally:
        plt.close(figure.fig)

    # Assert
    assert np.allclose(
        np.column_stack((scatter, line)),
        expected[["time_sec", "measured_signal", "time_sec", "fitted_curve"]],
    )
