#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the .env-respect + runtime-separation pattern.

Two coupled invariants:

1. On first figrecipe API use (deferred out of bare import — audit-cli §10),
   figrecipe walks parent dirs for ``.env`` (best-effort) and never raises when
   scitex-config is missing/broken or when no .env exists. A bare ``import
   figrecipe`` that never touches the public API performs no walk.
2. ``figrecipe._runtime_paths.runtime_dir(sub)`` resolves to
   ``<SCITEX_DIR>/figrecipe/runtime/<sub>/`` and creates it.

No mocks / monkeypatch — env vars are flipped via yield-based fixtures and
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
# Change A: .env walk-up call must not break import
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

    This exercises the real top-level dotenv try/except — no mocks. We run a
    child Python so cwd is a clean tmp_path (no project .env up the chain).
    """
    # Arrange: pristine tmp dir, no .env anywhere up to it.
    work = tmp_path / "no_env"
    work.mkdir()
    # Inject PYTHONPATH=<repo>/src so the child does not depend on the
    # editable-install .pth file. Some editable backends bake ``$HOME`` into
    # the .pth — when we override HOME below to suppress .env walk-up, those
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


def _run_first_api_use(tmp_path, dotenv_text, probe_names):
    """Run figrecipe's first public-API use in a child with a real .env in cwd.

    HOME is the work dir so the walk-up stops there; the child prints each
    probe's os.environ value (empty when not exported) on its own line.
    """
    work = tmp_path / "with_env"
    work.mkdir()
    (work / ".env").write_text(dotenv_text)
    script = textwrap.dedent(
        f"""
        import os
        import figrecipe
        figrecipe.subplots  # first public-attr access triggers the .env load
        for name in {list(probe_names)!r}:
            print(os.environ.get(name, ""))
        """
    )
    # PYTHONPATH=<this-package-src> so the child runs the *current* figrecipe
    # (covers editable installs pointing elsewhere and older pip installs).
    import figrecipe as _fr_local

    pkg_src_dir = str(Path(_fr_local.__file__).resolve().parent.parent)
    child_env = {k: v for k, v in os.environ.items() if k not in probe_names}
    child_env["HOME"] = str(work)
    child_env["PYTHONPATH"] = (
        pkg_src_dir + os.pathsep + child_env.get("PYTHONPATH", "")
    ).rstrip(os.pathsep)
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(work),
        capture_output=True,
        text=True,
        env=child_env,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_first_api_use_loads_dotenv_from_cwd(tmp_path):
    """A FIGRECIPE_* key in a cwd .env reaches os.environ on first API use.

    The .env walk-up is DEFERRED out of bare `import figrecipe` (audit-cli §10:
    importing scitex_config + the walk_up's filesystem stat calls dominate import
    on a network filesystem). It runs once, lazily, on the first public-attribute
    access -- touching ``figrecipe.subplots`` is what triggers it.
    """
    # Arrange
    dotenv_text = "FIGRECIPE_ENV_RESPECT_PROBE=hello\n"
    # Act
    lines = _run_first_api_use(
        tmp_path, dotenv_text, ["FIGRECIPE_ENV_RESPECT_PROBE"]
    )
    # Assert
    assert lines == ["hello"]


def test_first_api_use_does_not_export_unrelated_dotenv_keys(tmp_path):
    """A .env key figrecipe does not read must stay out of os.environ.

    scitex-config >= 0.4.0: a .env is exported only by name, so credentials
    kept next to figrecipe settings never reach figrecipe's subprocesses.
    """
    # Arrange
    dotenv_text = (
        "FIGRECIPE_ENV_RESPECT_PROBE=hello\n"
        "UNRELATED_DOTENV_PROBE_TOKEN=should-not-leak\n"
    )
    # Act
    lines = _run_first_api_use(
        tmp_path, dotenv_text, ["UNRELATED_DOTENV_PROBE_TOKEN"]
    )
    # Assert
    assert lines == [""]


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
