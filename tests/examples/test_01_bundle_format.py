"""Newcomer checks for the first bundle example."""

import subprocess
import sys
from pathlib import Path
from shutil import copyfile

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "01_bundle_format.py"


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


def test_example_compiles_under_py_compile():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    completed = subprocess.run(
        [sys.executable, "-m", "py_compile", str(target)],
        check=False,
        capture_output=True,
    )
    # Assert
    assert completed.returncode == 0, completed.stderr.decode(errors="replace")


def test_bundle_example_runs_without_the_scitex_umbrella(tmp_path):
    # Arrange
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    script = scripts / EXAMPLE.name
    copyfile(EXAMPLE, script)
    run_example = (
        "import runpy, sys; "
        "sys.argv[:] = sys.argv[1:]; "
        "runpy.run_path(sys.argv[0], run_name='__main__'); "
        "assert 'scitex' not in sys.modules"
    )
    # Act
    result = subprocess.run(
        [sys.executable, "-c", run_example, str(script)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    output = tmp_path / "01_bundle_format_out"
    generated = {path.name for path in output.iterdir()} if output.exists() else set()
    # Assert
    assert (
        result.returncode,
        {"figure.zip", "reproduced.png", "figure_yaml.yaml"} <= generated,
    ) == (0, True), result.stdout + result.stderr
