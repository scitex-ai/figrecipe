"""Smoke tests for the standalone CLI walkthrough."""

import os
import shlex
import subprocess
import sys
from pathlib import Path
from shutil import copyfile

import pytest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "11_cli_commands.sh"


def test_cli_commands_shell_file_exists():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    actually_exists = target.exists()
    # Assert
    assert actually_exists, f"missing example: {target}"


def test_cli_commands_passes_bash_syntax_check():
    # Arrange
    # Arrange
    # Act
    # Assert
    target = EXAMPLE
    # Act
    completed = subprocess.run(
        ["bash", "-n", str(target)],
        check=False,
        capture_output=True,
    )
    # Assert
    assert completed.returncode == 0, completed.stderr.decode(errors="replace")


@pytest.fixture(scope="module")
def walkthrough(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("walkthrough")
    checkout = scratch / "checkout"
    checkout.mkdir()
    script = checkout / EXAMPLE.name
    copyfile(EXAMPLE, script)
    workspace = scratch / "my figures"
    workspace.mkdir()

    completed = subprocess.run(
        ["bash", str(script)],
        env={**os.environ, "PYTHON": sys.executable},
        cwd=workspace,
        capture_output=True,
        text=True,
    )

    return completed, checkout, workspace / "11_cli_commands_out"


def test_walkthrough_writes_artifacts_in_working_directory(walkthrough):
    # Arrange
    completed, _, output = walkthrough
    # Act
    artifacts = {
        path.relative_to(run).as_posix()
        for run in output.glob("run.*")
        for path in run.rglob("*")
    }
    expected = {
        "demo.png",
        "demo.yaml",
        "reproduced.png",
        "cropped.png",
        "extracted/line.csv",
    }
    # Assert
    assert (completed.returncode, expected - artifacts) == (0, set()), (
        completed.stdout + completed.stderr
    )


def test_walkthrough_does_not_write_in_checkout(walkthrough):
    # Arrange
    _, checkout, _ = walkthrough
    # Act
    output = checkout / "11_cli_commands_out"
    # Assert
    assert not output.exists()


def test_walkthrough_prints_commands_for_selected_python(walkthrough):
    # Arrange
    completed, _, _ = walkthrough
    expected = [
        "info",
        "reproduce",
        "validate",
        "crop",
        "extract",
        "mcp",
        "mcp",
        "mcp",
        "gui",
        "--help",
        "reproduce",
    ]

    # Act
    commands = [
        shlex.split(line.removeprefix("   Command: "))
        for line in completed.stdout.splitlines()
        if line.startswith("   Command: ")
    ]

    # Assert
    assert [command[:4] for command in commands] == [
        [sys.executable, "-m", "figrecipe", subcommand] for subcommand in expected
    ]
