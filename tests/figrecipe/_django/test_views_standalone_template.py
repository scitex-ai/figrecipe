#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the standalone.html shell template that views.editor_page renders.

figrecipe prototyped the ``favicon_href`` context var and scitex-ui adopted it as
the shared contract (0.6.4), where ``standalone_shell.html`` renders the
``<link rel="icon">`` itself. figrecipe's own override was removed; these tests
pin that the favicon still renders — exactly ONCE, not zero times (override
removed and parent doesn't render it) and not twice (both render it).

Since scitex-ui 0.10.0 the shell brands the tab by DEFAULT: with no
``favicon_href`` supplied it renders the shared scitex-ui favicon partial
(``scitex_ui/img/scitex-favicon.svg``) instead of an unbranded tab, so the
no-favicon pin is "default brand icon exactly once", no longer "no icon link".
"""

import os
from urllib.parse import parse_qs, urlsplit

import django
import pytest
from django.test import RequestFactory


@pytest.fixture(scope="module")
def _django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


def _render(_django_ready, **context):
    from django.template.loader import render_to_string

    return render_to_string("figrecipe/standalone.html", context)


def test_favicon_renders_exactly_once(_django_ready):
    # Arrange: the parent shell renders the icon link in <head>, outside the
    # extra_css block, so a figrecipe override would DUPLICATE it, not replace it.
    href = "data:image/svg+xml,<svg/>"
    # Act
    html = _render(_django_ready, favicon_href=href, working_dir="/tmp")
    # Assert
    assert html.count('rel="icon"') == 1


def test_favicon_href_reaches_the_markup(_django_ready):
    # Arrange
    href = "data:image/svg+xml,<svg/>"
    # Act
    html = _render(_django_ready, favicon_href=href, working_dir="/tmp")
    # Assert
    assert "data:image/svg+xml" in html


def test_default_favicon_renders_once_when_none_supplied(_django_ready):
    # Arrange: since scitex-ui 0.10.0 the shell's documented default is the
    # shared SciTeX brand favicon, rendered by the parent shell exactly once
    # (a figrecipe override would duplicate it, an unbranded tab would drop it).
    # Act
    html = _render(_django_ready, working_dir="/tmp")
    # Assert
    assert html.count('rel="icon"') == 1


def test_app_stylesheet_survives_the_override_removal(_django_ready):
    # Arrange: the extra_css block still carries figrecipe's own stylesheet — only
    # the duplicate favicon link was removed from it.
    # Act
    html = _render(_django_ready, working_dir="/tmp")
    # Assert
    assert "index.css" in html


def test_editor_page_defaults_to_the_system_theme(_django_ready):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/")
    # Act
    html = editor_page(request).content.decode()
    # Assert
    assert 'data-theme-default="system"' in html


@pytest.fixture
def _initial_recipe():
    recipe = "figures/first & second.yaml"
    previous = os.environ.get("FIGRECIPE_INITIAL_RECIPE")
    os.environ["FIGRECIPE_INITIAL_RECIPE"] = recipe
    try:
        yield recipe
    finally:
        if previous is None:
            os.environ.pop("FIGRECIPE_INITIAL_RECIPE", None)
        else:
            os.environ["FIGRECIPE_INITIAL_RECIPE"] = previous


def test_editor_page_redirects_to_initial_recipe(_django_ready, _initial_recipe):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/?theme=dark")
    # Act
    response = editor_page(request)
    # Assert
    assert (response.status_code, parse_qs(urlsplit(response["Location"]).query)) == (
        302,
        {"recipe": [_initial_recipe], "theme": ["dark"]},
    )


def test_editor_page_accepts_an_explicit_recipe(_django_ready, _initial_recipe):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/?recipe=other.yaml")
    # Act
    response = editor_page(request)
    # Assert
    assert response.status_code == 200


# EOF


def test_editor_page_uses_explicit_working_directory(
    _django_ready, _initial_recipe, tmp_path
):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/", {"working_dir": str(tmp_path), "recipe": ""})
    # Act
    response = editor_page(request)
    # Assert
    assert f'data-working-dir="{tmp_path}"' in response.content.decode()
