#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""``api/new`` puts a new figure in the project's figure folder.

Mirrors ``src/figrecipe/_django/handlers/_files_new.py`` (PS-204).

A Hub project from a SciTeX template keeps its figures in ``figures/``, and
the first-researcher journey found FigRecipe writing ``new_figure_001.yaml``,
its PNG and data next to README.md at the project root. A workspace without
that folder keeps the root and is not given one.
"""

import json
import os
from pathlib import Path

import pytest

django = pytest.importorskip("django")


@pytest.fixture(scope="module", autouse=True)
def _django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


@pytest.fixture
def _clean_new_editor_cache():
    from figrecipe._django.services import _editor_cache

    before = set(_editor_cache)
    yield
    for key in set(_editor_cache) - before:
        _editor_cache.pop(key, None)


def _create(workspace):
    from django.test import RequestFactory

    from figrecipe._django.handlers.files import handle_api_new

    request = RequestFactory().get(f"api/new?working_dir={workspace}")
    return json.loads(handle_api_new(request, None).content)


def test_new_figure_lands_in_the_projects_figures_folder(
    tmp_path, _clean_new_editor_cache
):
    # Arrange
    (tmp_path / "figures").mkdir()
    # Act
    payload = _create(tmp_path)
    # Assert
    written = sorted(
        p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("new_figure_001*")
    )
    assert (payload.get("file"), written[:2]) == (
        "figures/new_figure_001.yaml",
        ["figures/new_figure_001.png", "figures/new_figure_001.yaml"],
    )


def test_a_workspace_without_a_figures_folder_keeps_its_root(
    tmp_path, _clean_new_editor_cache
):
    # Arrange
    # Act
    payload = _create(tmp_path)
    # Assert
    assert (payload.get("file"), (tmp_path / "figures").exists()) == (
        "new_figure_001.yaml",
        False,
    )


def test_handler_is_reexported_from_files():
    # Arrange
    from figrecipe._django.handlers import _files_new, files

    # Act
    exported = files.handle_api_new
    # Assert
    assert exported is _files_new.handle_api_new
