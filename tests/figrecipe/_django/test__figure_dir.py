#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mirrors ``src/figrecipe/_django/_figure_dir.py`` (PS-204).

The rule itself, and the editor outputs that follow it: gallery copies and
composed canvases land in a project's ``figures/`` (``api/new`` is covered
in ``handlers/test__files_new.py``).
"""

import base64
import io
import json
import os

import pytest

from figrecipe._django._figure_dir import figure_dir, figure_dir_rel


def test_a_project_with_a_figures_folder_uses_it(tmp_path):
    # Arrange
    (tmp_path / "figures").mkdir()
    # Act
    rel, absolute = figure_dir_rel(tmp_path), figure_dir(tmp_path)
    # Assert
    assert (rel, absolute) == ("figures", tmp_path / "figures")


def test_a_workspace_without_one_keeps_its_root(tmp_path):
    # Arrange
    # Act
    rel, absolute = figure_dir_rel(tmp_path), figure_dir(tmp_path)
    # Assert
    assert (rel, absolute, (tmp_path / "figures").exists()) == ("", tmp_path, False)


def test_a_file_named_figures_is_not_a_folder(tmp_path):
    # Arrange
    (tmp_path / "figures").write_text("not a directory")
    # Act
    rel = figure_dir_rel(tmp_path)
    # Assert
    assert rel == ""


django = pytest.importorskip("django")


@pytest.fixture(scope="module", autouse=True)
def _django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


def _post(path, body):
    from django.test import RequestFactory

    return RequestFactory().post(
        path, data=json.dumps(body), content_type="application/json"
    )


def _png_b64():
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (20, 10), "white").save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def test_gallery_add_copies_the_template_into_figures(tmp_path):
    # Arrange
    from figrecipe._django.handlers.gallery import GALLERY_TEMPLATES, handle_gallery_add

    (tmp_path / "figures").mkdir()
    name = next(iter(GALLERY_TEMPLATES.values()))[0]["name"]
    request = _post(f"api/gallery/add?working_dir={tmp_path}", {"template": name})
    # Act
    payload = json.loads(handle_gallery_add(request, None).content)
    # Assert
    assert (
        payload.get("recipe_path"),
        (tmp_path / "figures" / f"{name}.yaml").is_file(),
    ) == (
        f"figures/{name}.yaml",
        True,
    )


def test_compose_save_writes_into_figures(tmp_path):
    # Arrange
    from figrecipe._django.handlers.compose import handle_compose_save

    (tmp_path / "figures").mkdir()
    figure = {
        "path": "a.yaml",
        "x": 0,
        "y": 0,
        "width": 20,
        "height": 10,
        "image": _png_b64(),
    }
    request = _post("api/compose", {"figures": [figure], "working_dir": str(tmp_path)})
    # Act
    payload = json.loads(handle_compose_save(request, None).content)
    # Assert
    assert payload.get("path") == str(tmp_path / "figures" / "composed.png")
