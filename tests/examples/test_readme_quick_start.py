"""Check the public README install path and run its starter recipe."""

import re
import shlex
import subprocess
import sys
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"


def _command_block(section, language):
    match = re.search(rf"```{language}\n(.*?)\n```", section, re.DOTALL)
    return match[1]


def test_first_install_command_uses_the_core_package():
    # Arrange
    readme = README.read_text(encoding="utf-8")
    # Act
    command = shlex.split(_command_block(readme, "bash"))
    # Assert
    assert command == ["python", "-m", "pip", "install", "figrecipe"]


def test_quick_start_names_the_browser_editor_extra():
    # Arrange
    readme = README.read_text(encoding="utf-8")
    # Act
    quick_start = readme.split("## Quick Start\n", 1)[1].split("\n## ", 1)[0]
    # Assert
    assert "python -m pip install" in quick_start and "figrecipe[editor]" in quick_start


def test_quick_start_runs_from_an_empty_directory(tmp_path):
    # Arrange
    readme = README.read_text(encoding="utf-8")
    quick_start = readme.split("## Quick Start\n", 1)[1].split("\n## ", 1)[0]
    script = _command_block(quick_start, "python")
    # Act
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, check=True)
    # Assert
    assert {"figure.png", "figure.yaml", "figure_data"} <= {
        path.name for path in tmp_path.iterdir()
    }
