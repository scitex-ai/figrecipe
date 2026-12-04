#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for the file-tree recipe-detection helpers.

Guards the 2026-07-13 fix: a listed file the backend refuses to read (e.g. a
symlinked node_modules/@scitex/ui escaping the root, which scitex-app's
FileSystemBackend rejects with ``ValueError("Path traversal detected")``) must
be treated as "not a recipe", never propagate out and 500 the whole
``/api/files`` tree.
"""

import os
from pathlib import Path

import pytest

django = pytest.importorskip("django")


@pytest.fixture(scope="module")
def _django_ready():
    # Importing the handlers package (via _files_tree) wires Django models
    # from scitex-app's chat app, so settings must be configured first.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


class _RaisingBackend:
    """Files backend whose read() raises, mimicking the traversal guard."""

    def __init__(self, exc):
        self._exc = exc

    def read(self, path):
        raise self._exc

    def exists(self, path):
        return False


def test_is_figrecipe_yaml_rel_returns_false_on_value_error(_django_ready):
    # Arrange -- backend rejects the path like scitex-app's traversal guard.
    from figrecipe._django.handlers._files_tree import _is_figrecipe_yaml_rel

    backend = _RaisingBackend(ValueError("Path traversal detected: 'x'"))
    # Act
    result = _is_figrecipe_yaml_rel("escaping/symlink.yml", backend)
    # Assert
    assert result is False


def test_is_figrecipe_yaml_rel_returns_false_on_os_error(_django_ready):
    # Arrange -- pre-existing behaviour must be preserved.
    from figrecipe._django.handlers._files_tree import _is_figrecipe_yaml_rel

    backend = _RaisingBackend(OSError("boom"))
    # Act
    result = _is_figrecipe_yaml_rel("unreadable.yml", backend)
    # Assert
    assert result is False


def test_enrich_tree_skips_value_error_file_without_raising(_django_ready):
    # Arrange -- a one-file tree whose only entry escapes the root.
    from figrecipe._django.handlers._files_tree import _enrich_tree

    backend = _RaisingBackend(ValueError("Path traversal detected: 'x'"))
    tree = [{"type": "file", "name": "codecov.yml", "path": "node_modules/x.yml"}]
    # Act -- must not propagate the ValueError up to the API dispatcher.
    enriched = _enrich_tree(tree, Path("/tmp"), None, backend)
    # Assert
    assert enriched == []


def _saved_recipe_text() -> str:
    """A recipe shaped like a saved one: a long style block before `axes:`."""
    style = "\n".join(f"    style_key_{i:03d}_mm: {i}" for i in range(200))
    return (
        "figrecipe: '1.0'\n"
        "figure:\n"
        "  figsize: [2.7, 2.1]\n"
        "  style:\n"
        f"{style}\n"
        "axes:\n"
        "  ax_0_0:\n"
        "    calls: []\n"
    )


class _TextBackend:
    def __init__(self, text):
        self._text = text

    def read(self, path):
        return self._text

    def exists(self, path):
        return False


def test_recipe_whose_axes_key_follows_a_long_style_block_is_detected(
    _django_ready,
):
    # Arrange -- the top-level `axes:` key sits well past the first 2 KB.
    from figrecipe._django.handlers._files_tree import (
        _is_figrecipe_yaml,
        _is_figrecipe_yaml_rel,
    )

    text = _saved_recipe_text()
    backend = _TextBackend(text)
    # Act
    detected = (
        _is_figrecipe_yaml_rel("figures/sample_plot.yaml", backend),
        _is_figrecipe_yaml(Path("figures/sample_plot.yaml"), backend),
    )
    # Assert
    assert (text.index("\naxes:") > 2048, detected) == (True, (True, True))


def test_yaml_without_recipe_keys_is_still_not_a_recipe(_django_ready):
    # Arrange
    from figrecipe._django.handlers._files_tree import _is_figrecipe_yaml_rel

    backend = _TextBackend("name: ci\non: push\njobs:\n  build: {}\n" * 200)
    # Act
    detected = _is_figrecipe_yaml_rel(".github/workflows/ci.yml", backend)
    # Assert
    assert detected is False


# EOF
