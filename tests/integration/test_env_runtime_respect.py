#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the no-.env + runtime-separation pattern.

Two coupled invariants:

1. figrecipe never reads a ``.env`` file -- not at import and not on first
   API use. Settings come from the process environment or from
   ``{~,<project-root>}/.scitex/figrecipe/`` through scitex-config.
2. ``figrecipe._runtime_paths.runtime_dir(sub)`` resolves to
   ``<SCITEX_DIR>/figrecipe/runtime/<sub>/`` and creates it.

No mocks / monkeypatch -- env vars are flipped via yield-based fixtures and
filesystem state via ``tmp_path``.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Fixtures (no monkeypatch — pure env-var set/restore)
# ---------------------------------------------------------------------------


@pytest.fixture
def scitex_dir_env(tmp_path):
    """Set SCITEX_DIR to a clean tmp path; restore prior value on teardown."""
    # Arrange: snapshot prior env value.
    prev = os.environ.get("SCITEX_DIR")
    os.environ["SCITEX_DIR"] = str(tmp_path)
    try:
        yield tmp_path
    finally:
        if prev is None:
            os.environ.pop("SCITEX_DIR", None)
        else:
            os.environ["SCITEX_DIR"] = prev


@pytest.fixture
def scitex_dir_unset():
    """Ensure SCITEX_DIR is unset for the test; restore on teardown."""
    prev = os.environ.pop("SCITEX_DIR", None)
    try:
        yield
    finally:
        if prev is not None:
            os.environ["SCITEX_DIR"] = prev


# ---------------------------------------------------------------------------
# Change A: figrecipe never reads .env
# ---------------------------------------------------------------------------


def test_import_figrecipe_exposes_version():
    # Arrange
    sys.modules.pop("figrecipe", None)
    # Act
    mod = importlib.import_module("figrecipe")
    # Assert
    assert isinstance(mod.__version__, str)


def test_import_in_subprocess_with_no_dotenv_succeeds(tmp_path):
    """A subprocess `import figrecipe` from a dir with no .env must exit 0.

    No mocks: we run a
    child Python so cwd is a clean tmp_path (no project .env up the chain).
    """
    # Arrange: pristine tmp dir, no .env anywhere up to it.
    work = tmp_path / "no_env"
    work.mkdir()
    # Inject PYTHONPATH=<repo>/src so the child does not depend on the
    # editable-install .pth file. Some editable backends bake ``$HOME`` into
    # the .pth — when we override HOME below to isolate the child, those
    # backends strip the repo src/ from sys.path and `import figrecipe`
    # resolves to a namespace package without ``__version__``. PYTHONPATH is
    # honoured before any .pth processing, so the child always finds the
    # in-tree figrecipe regardless of install style.
    import figrecipe as _fr_local

    pkg_src_dir = str(Path(_fr_local.__file__).resolve().parent.parent)
    child_env = {**os.environ, "HOME": str(work)}  # stop walk_up at fake HOME
    child_env["PYTHONPATH"] = (
        pkg_src_dir + os.pathsep + child_env.get("PYTHONPATH", "")
    ).rstrip(os.pathsep)
    # Act
    result = subprocess.run(
        [sys.executable, "-c", "import figrecipe; print(figrecipe.__version__)"],
        cwd=str(work),
        capture_output=True,
        text=True,
        env=child_env,
    )
    # Assert
    assert result.returncode == 0, result.stderr


def test_first_api_use_does_not_read_dotenv(tmp_path):
    """A .env in cwd/HOME never reaches os.environ, even for FIGRECIPE_* keys.

    The child touches ``figrecipe.subplots`` (first public-API use) and then
    reports both probes; each must still be unset.
    """
    # Arrange
    work = tmp_path / "with_env"
    work.mkdir()
    (work / ".env").write_text(
        "FIGRECIPE_ENV_RESPECT_PROBE=hello\n"
        "UNRELATED_DOTENV_PROBE_TOKEN=should-not-leak\n"
    )
    probes = ["FIGRECIPE_ENV_RESPECT_PROBE", "UNRELATED_DOTENV_PROBE_TOKEN"]
    script = textwrap.dedent(
        f"""
        import os
        import figrecipe
        figrecipe.subplots  # first public-attr access
        for name in {probes!r}:
            print(repr(os.environ.get(name, "")))
        """
    )
    import figrecipe as _fr_local

    pkg_src_dir = str(Path(_fr_local.__file__).resolve().parent.parent)
    child_env = {k: v for k, v in os.environ.items() if k not in probes}
    child_env["HOME"] = str(work)
    child_env["PYTHONPATH"] = (
        pkg_src_dir + os.pathsep + child_env.get("PYTHONPATH", "")
    ).rstrip(os.pathsep)
    # Act
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(work),
        capture_output=True,
        text=True,
        env=child_env,
    )
    # Assert
    assert result.stdout.splitlines() == ["''", "''"], result.stderr


# ---------------------------------------------------------------------------
# Change B: runtime-path resolver — real filesystem, real env, no mocks
# ---------------------------------------------------------------------------


def test_runtime_dir_uses_runtime_subdir(scitex_dir_env):
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    expected = scitex_dir_env / "figrecipe" / "runtime" / "cache"
    # Act
    out = runtime_dir("cache")
    # Assert
    assert out == expected


def test_runtime_dir_creates_directory(scitex_dir_env):
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    # Act
    out = runtime_dir("cache")
    # Assert
    assert out.is_dir()


def test_runtime_dir_no_sub_returns_runtime_root(scitex_dir_env):
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    expected = scitex_dir_env / "figrecipe" / "runtime"
    # Act
    out = runtime_dir()
    # Assert
    assert out == expected


def test_runtime_dir_nested_sub_path(scitex_dir_env):
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    expected = scitex_dir_env / "figrecipe" / "runtime" / "cache" / "png"
    # Act
    out = runtime_dir("cache/png")
    # Assert
    assert out == expected


def test_runtime_dir_top_level_is_runtime_not_pkg_root(scitex_dir_env):
    """Guard rail: the resolver must NOT return ``<SCITEX>/figrecipe/<sub>``
    (the legacy layout) — runtime must live under a ``runtime/`` sibling.
    """
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    legacy = scitex_dir_env / "figrecipe" / "jobs"
    # Act
    out = runtime_dir("jobs")
    # Assert
    assert out != legacy


def test_runtime_dir_ensure_false_does_not_create(scitex_dir_env):
    # Arrange
    from figrecipe._runtime_paths import runtime_dir

    # Act
    out = runtime_dir("not_yet", ensure=False)
    # Assert
    assert not out.exists()


def test_cli_warns_on_ignored_figrecipe_config(tmp_path):
    # Arrange
    environment = dict(os.environ, FIGRECIPE_CONFIG=str(tmp_path / "old-config.yaml"))

    # Act
    result = subprocess.run(
        [sys.executable, "-m", "figrecipe", "--version"],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )

    # Assert
    assert "FIGRECIPE_CONFIG is ignored" in result.stderr
