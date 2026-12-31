"""Exercise the gallery runner with an actual standalone example."""

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.mark.parametrize(
    ("argument", "status"), [("--help", 0), ("-h", 0), ("--unknown", 2)]
)
def test_runner_checks_arguments_before_creating_outputs(tmp_path, argument, status):
    # Arrange
    runner = shutil.copyfile(EXAMPLES / "00_run_all.sh", tmp_path / "00_run_all.sh")

    # Act
    completed = subprocess.run(
        ["bash", str(runner), argument],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10,
    )
    usage_output = completed.stdout if status == 0 else completed.stderr

    # Assert
    assert (
        completed.returncode,
        "Usage:" in usage_output,
        (tmp_path / "00_run_all_out").exists(),
    ) == (status, True, False)


def test_runner_reports_missing_python_before_creating_outputs(tmp_path):
    # Arrange
    runner = shutil.copyfile(EXAMPLES / "00_run_all.sh", tmp_path / "00_run_all.sh")
    shutil.copyfile(EXAMPLES / "01_bundle_format.py", tmp_path / "01_bundle_format.py")
    python = tmp_path / "missing python"

    # Act
    completed = subprocess.run(
        ["bash", str(runner)],
        cwd=tmp_path,
        env={**os.environ, "PYTHON": str(python)},
        capture_output=True,
        text=True,
        timeout=10,
    )

    # Assert
    assert (
        completed.returncode,
        f"Python interpreter not found or not executable: {python}" in completed.stderr,
        (tmp_path / "00_run_all_out").exists(),
    ) == (127, True, False)


def test_runner_skips_intentional_diagram_failures(tmp_path):
    # Arrange
    names = ("09b_diagram_NG_patterns.py", "10a_figrecipe_concept_diagram_error.py")
    runner = shutil.copyfile(EXAMPLES / "00_run_all.sh", tmp_path / "00_run_all.sh")
    for name in ("01_bundle_format.py", *names):
        shutil.copyfile(EXAMPLES / name, tmp_path / name)

    # Act
    completed = subprocess.run(
        ["bash", str(runner)],
        cwd=tmp_path,
        env={**os.environ, "PYTHON": sys.executable},
        capture_output=True,
        text=True,
        timeout=60,
    )
    skipped = [
        name for name in names if f"{name} (interactive/special)" in completed.stdout
    ]

    # Assert
    assert (
        completed.returncode,
        skipped,
        "1 passed, 0 failed, 2 skipped" in completed.stdout,
    ) == (0, list(names), True), completed.stdout + completed.stderr


@pytest.mark.parametrize("interpreter", ["absolute", "relative", "relative_path"])
def test_runner_keeps_repeated_runs_in_separate_output_folders(tmp_path, interpreter):
    # Arrange
    copied_examples = tmp_path / "example scripts"
    copied_examples.mkdir()
    runner = shutil.copyfile(
        EXAMPLES / "00_run_all.sh", copied_examples / "00_run_all.sh"
    )
    shutil.copyfile(
        EXAMPLES / "01_bundle_format.py", copied_examples / "01_bundle_format.py"
    )
    python = sys.executable
    env = dict(os.environ)
    if interpreter != "absolute":
        launcher = copied_examples / "test-python"
        launcher.write_text(
            f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n', encoding="utf-8"
        )
        launcher.chmod(0o755)
        python = "./test-python"
        if interpreter == "relative_path":
            env["PATH"] = f"{copied_examples.name}{os.pathsep}{env['PATH']}"
            python = launcher.name
    # Act
    runs = [
        subprocess.run(
            ["bash", str(runner)],
            cwd=tmp_path,
            env={**env, "PYTHON": python},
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
