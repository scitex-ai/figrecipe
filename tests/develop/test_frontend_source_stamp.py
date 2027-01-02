"""The tracked editor bundle must be built from the tracked frontend source.

A source checkout (editable install, or a Hub that mounts this repository)
serves ``static/figrecipe`` as committed. When a frontend change lands without
``npm run build``, PyPI still gets a fresh build from the release job while
every source checkout keeps the old editor: FigRecipe 0.47.3 listed a
project's recipes through api/files, yet a Hub mounting the 0.47.3 tag still
read "No figures yet" because its bundle predated the change.
"""

import importlib.util
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".github/ci/frontend-source-stamp.py"
spec = importlib.util.spec_from_file_location("frontend_source_stamp", SCRIPT)
stamp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stamp)


def test_tracked_bundle_was_built_from_current_source():
    # Arrange
    # Act
    error = stamp.check()
    # Assert
    assert error is None, error


def test_served_bundle_offers_project_recipes():
    """The editor a source checkout serves renders the project-recipe list."""
    # Arrange
    assets = stamp.BUNDLE / "assets"
    entry = (assets / "workspace.js").read_text()
    chunks = re.findall(r'from"\./([^"]+\.js)"', entry)
    # Act
    code = entry + "".join((assets / name).read_text() for name in chunks)
    # Assert
    assert ("project-recipes__chip" in code, "Open %s from this project" in code) == (
        True,
        True,
    )


def test_every_file_the_bundle_names_is_there():
    # Arrange
    manifest = json.loads((stamp.BUNDLE / ".vite/manifest.json").read_text())
    named = {entry["file"] for entry in manifest.values()}
    for entry in manifest.values():
        named.update(entry.get("css", []), entry.get("assets", []))
    # Act
    missing = sorted(name for name in named if not (stamp.BUNDLE / name).is_file())
    # Assert
    assert missing == []


def test_served_bundle_uses_current_package_version():
    # Arrange
    version = re.search(
        r'^version = "([^"]+)"', (REPO / "pyproject.toml").read_text(), re.M
    )[1]
    assets = stamp.BUNDLE / "assets"
    entry = (assets / "workspace.js").read_text()
    editor_chunk = re.search(r'from"\./(mobile-[^"]+\.js)"', entry)[1]
    # Act
    fallback_in_both_entries = (
        f'"{version}"' in entry,
        f'"{version}"' in (assets / editor_chunk).read_text(),
    )
    # Assert
    assert fallback_in_both_entries == (True, True)


def test_build_script_writes_the_stamp():
    # Arrange
    package = json.loads((stamp.FRONTEND / "package.json").read_text())
    # Act
    scripts = package["scripts"]
    # Assert
    # npm runs `postbuild` after every `npm run build`; `build` itself stays the
    # plain `tsc && vite build` the SDK's Vite-output detection recognises.
    assert (
        scripts["build"],
        scripts["postbuild"].endswith("frontend-source-stamp.py stamp"),
    ) == ("tsc && vite build", True)


@pytest.fixture
def tree(tmp_path):
    frontend, bundle = tmp_path / "frontend", tmp_path / "bundle"
    (frontend / "src").mkdir(parents=True)
    bundle.mkdir()
    (frontend / "src/App.tsx").write_text("export const a = 1;\n")
    (frontend / "package.json").write_text("{}\n")
    stamp.stamp(frontend, bundle)
    return frontend, bundle


@pytest.mark.parametrize("change", ["edit", "add", "remove", "lock"])
def test_source_change_without_rebuild_is_refused(tree, change):
    # Arrange
    frontend, bundle = tree
    actions = {
        "edit": lambda: (frontend / "src/App.tsx").write_text("export const a = 2;\n"),
        "add": lambda: (frontend / "src/New.tsx").write_text("export {};\n"),
        "remove": lambda: (frontend / "src/App.tsx").unlink(),
        "lock": lambda: (frontend / "package-lock.json").write_text("{}\n"),
    }
    actions[change]()
    # Act
    error = stamp.check(frontend, bundle)
    # Assert
    assert error is not None and "npm run build" in error


@pytest.mark.parametrize("change", ["test", "node_modules"])
def test_files_the_build_does_not_read_are_ignored(tree, change):
    # Arrange
    frontend, bundle = tree
    target = frontend / change / "x.ts"
    target.parent.mkdir()
    target.write_text("ignored\n")
    # Act
    error = stamp.check(frontend, bundle)
    # Assert
    assert error is None


def test_missing_stamp_is_refused(tree):
    # Arrange
    frontend, bundle = tree
    (bundle / stamp.STAMP).unlink()
    # Act
    error = stamp.check(frontend, bundle)
    # Assert
    assert "missing" in error
