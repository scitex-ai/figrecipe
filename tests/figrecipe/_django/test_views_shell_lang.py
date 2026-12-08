#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The FigRecipe shell renders the request's language and pane preferences.

Card figrecipe-ja-shell-lang-context-20261003: the JA catalog payload was
correct but the page rendered ``<html lang=\"en\">`` under an active JA
request, because no figrecipe context carried ``shell_lang`` and the SDK
shell template defaults the absent key to ``en``. Both defining consumers --
``views.editor_page`` and ``workspace.build_workspace_context`` -- carry
that key from the public SDK ``shell_context``, which resolves the active
Django language.
Each test makes a single assertion (STX-TQ007); no mocks (PA-306).
"""

import os
import re

import django
import pytest
from django.test import RequestFactory
from django.utils import translation


@pytest.fixture(scope="module")
def _django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


def _html_lang(html: str):
    match = re.search(r'<html[^>]*lang="([^"]*)"', html)
    return match.group(1) if match else None


def test_editor_page_renders_lang_ja_under_ja_request(_django_ready):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/")
    # Act -- rendered lang="en" while the key was missing from the context.
    with translation.override("ja"):
        html = editor_page(request).content.decode()
    # Assert
    assert _html_lang(html) == "ja"


@pytest.mark.parametrize(
    ("ai_setting", "expected_class"),
    [(None, "ws-ai-pane"), ("0", "ws-ai-pane ws-pane-unused")],
)
def test_editor_page_respects_standalone_ai_pane_opt_out(
    _django_ready, ai_setting, expected_class
):
    # Arrange
    from figrecipe._django.views import editor_page

    request = RequestFactory().get("/")
    previous = os.environ.pop("FIGRECIPE_AI", None)
    # Act
    try:
        if ai_setting is not None:
            os.environ["FIGRECIPE_AI"] = ai_setting
        html = editor_page(request).content.decode()
    finally:
        os.environ.pop("FIGRECIPE_AI", None)
        if previous is not None:
            os.environ["FIGRECIPE_AI"] = previous

    # Assert
    assert f'class="{expected_class}"' in html


def test_workspace_context_carries_shell_lang_ja(_django_ready):
    # Arrange
    from figrecipe._django.workspace import build_workspace_context

    request = RequestFactory().get("/")
    # Act -- the builder dict had no shell_lang key at all.
    with translation.override("ja"):
        context = build_workspace_context(request)
    # Assert
    assert context.get("shell_lang") == "ja"
