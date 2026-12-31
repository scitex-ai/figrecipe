"""Compile-only smoke for examples/09c_diagram_shapes.py (PS303)."""

import subprocess
import sys
from pathlib import Path
from shutil import copyfile

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "09c_diagram_shapes.py"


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


def test_shape_gallery_example_exports_all_figures(tmp_path):
    # Arrange
    script = tmp_path / EXAMPLE.name
    copyfile(EXAMPLE, script)
    # Act
    result = subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True
    )
    generated = {path.name for path in tmp_path.rglob("*") if path.is_file()}
    # Assert
    assert (
        result.returncode,
        ({"shape_gallery.png", "data_pipeline.png", "software_arch.png"} <= generated),
    ) == (0, True), result.stdout + result.stderr
