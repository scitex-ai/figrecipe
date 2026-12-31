"""Exercise the public diagram-icons script without fetching assets."""

import subprocess
import sys
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "13_diagram_icons.py"


def run_example(workdir, *args):
    return subprocess.run(
        [sys.executable, str(EXAMPLE), *map(str, args)],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_help_describes_icon_sources(tmp_path):
    # Arrange
    argument = "--help"

    # Act
    completed = run_example(tmp_path, argument)

    # Assert
    assert (
        completed.returncode,
        "--archive" in completed.stdout,
        "--download" in completed.stdout,
    ) == (0, True, True)


def test_uncached_example_explains_how_to_provide_icons(tmp_path):
    # Arrange
    cache = tmp_path / "empty-cache"

    # Act
    completed = run_example(tmp_path, "--cache-dir", cache)

    # Assert
    assert (
        completed.returncode,
        "not cached" in completed.stderr,
        "--archive" in completed.stderr,
        "Traceback" in completed.stderr,
        (tmp_path / "13_diagram_icons_out").exists(),
    ) == (2, True, True, False, False)


def test_unverified_archive_does_not_render_or_populate_cache(tmp_path):
    # Arrange
    archive = tmp_path / "incorrect.zip"
    archive.write_bytes(b"not the pinned ZIP")
    cache = tmp_path / "empty-cache"

    # Act
    completed = run_example(tmp_path, "--archive", archive, "--cache-dir", cache)

    # Assert
    assert (
        completed.returncode,
        "checksum mismatch" in completed.stderr,
        cache.exists(),
        (tmp_path / "13_diagram_icons_out").exists(),
    ) == (2, True, False, False)
