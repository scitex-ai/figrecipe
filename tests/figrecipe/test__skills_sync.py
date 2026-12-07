"""The installed figrecipe skill is detected as stale against this package."""

import json
import shutil

import pytest

import figrecipe._skills_sync as sync
from figrecipe._skills_sync import (
    FIX_COMMAND,
    SOURCE_DIR,
    skills_projection_is_stale,
    warn_if_installed_skill_is_stale,
)


def _projection(root, source, copy=True):
    """Lay out a scitex-dev skill projection under ``root``."""
    root.mkdir(parents=True, exist_ok=True)
    (root / ".scitex-skills.json").write_text(
        json.dumps({"skills": [{"name": "figrecipe", "source": str(source)}]})
    )
    if copy:
        shutil.copytree(SOURCE_DIR, root / "figrecipe")
    return root


def test_identical_projection_is_not_stale(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", SOURCE_DIR)
    # Act
    stale = skills_projection_is_stale(root)
    # Assert
    assert stale is False


def test_projection_missing_a_new_leaf_is_stale(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", SOURCE_DIR)
    leaf = sorted((root / "figrecipe").glob("*.md"))[-1]
    leaf.unlink()
    # Act
    stale = skills_projection_is_stale(root)
    # Assert
    assert stale is True


def test_projection_with_old_text_is_stale(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", SOURCE_DIR)
    (root / "figrecipe" / "SKILL.md").write_text("old")
    # Act
    stale = skills_projection_is_stale(root)
    # Assert
    assert stale is True


def test_projection_installed_from_another_environment_is_left_alone(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", tmp_path / "other-venv" / "figrecipe")
    (root / "figrecipe" / "SKILL.md").write_text("old")
    # Act
    stale = skills_projection_is_stale(root)
    # Assert
    assert stale is False


def test_no_projection_means_nothing_to_do(tmp_path):
    # Arrange
    root = tmp_path / "never-installed"
    # Act
    stale = skills_projection_is_stale(root)
    # Assert
    assert stale is False


def test_stale_copy_warns_once_per_process(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", SOURCE_DIR)
    (root / "figrecipe" / "SKILL.md").write_text("old")
    sync._WARNED = False
    # Act
    first, second = (
        warn_if_installed_skill_is_stale(root),
        warn_if_installed_skill_is_stale(root),
    )
    # Assert
    assert (first, second) == (True, False)


def test_stale_check_writes_nothing(tmp_path):
    # Arrange
    root = _projection(tmp_path / "public", SOURCE_DIR)
    (root / "figrecipe" / "SKILL.md").write_text("old")
    sync._WARNED = False
    # Act
    warn_if_installed_skill_is_stale(root)
    # Assert
    assert (root / "figrecipe" / "SKILL.md").read_text() == "old"


def test_fix_command_names_the_scitex_dev_installer():
    # Arrange
    expected = "scitex-dev dev skills install --package figrecipe"
    # Act
    command = FIX_COMMAND
    # Assert
    assert command == expected


@pytest.mark.parametrize("leaf", ["33_diagram-icons.md", "SKILL.md"])
def test_package_ships_the_icon_skill_leaf(leaf):
    # Arrange
    path = SOURCE_DIR / leaf
    # Act
    exists = path.is_file()
    # Assert
    assert exists
