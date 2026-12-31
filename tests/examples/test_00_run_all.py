"""Exercise the gallery runner with an actual standalone example."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def test_runner_keeps_repeated_runs_in_separate_output_folders(tmp_path):
    # Arrange
    copied_examples = tmp_path / "example scripts"
    copied_examples.mkdir()
    runner = shutil.copyfile(
        EXAMPLES / "00_run_all.sh", copied_examples / "00_run_all.sh"
    )
    shutil.copyfile(
        EXAMPLES / "01_bundle_format.py", copied_examples / "01_bundle_format.py"
    )
    # Act
    runs = [
        subprocess.run(
            ["bash", str(runner)],
            cwd=tmp_path,
            env={**os.environ, "PYTHON": sys.executable},
            capture_output=True,
            text=True,
            timeout=60,
        )
        for _ in range(2)
    ]
    run_dirs = sorted((tmp_path / "00_run_all_out").glob("run.*"))
    # Assert
    assert (
        [run.returncode for run in runs],
        [(run / "01_bundle_format_out" / "figure.zip").is_file() for run in run_dirs],
        [(run / "run.log").is_file() for run in run_dirs],
        (copied_examples / "01_bundle_format_out").exists(),
        list(copied_examples.glob(".00_run_all.*")),
    ) == ([0, 0], [True, True], [True, True], False, [])
