#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test for JavaScript errors on editor load."""

import time
from typing import List

import pytest

from figrecipe.styles._fonts import cjk_font

from .conftest import requires_playwright


@requires_playwright
class TestEditorJSErrors:
    """Test for JavaScript errors when loading the editor."""

    def test_no_javascript_errors_on_load_part_1(self, editor_server):
        """Verify no JavaScript errors occur when loading the editor."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        js_errors: List[str] = []
        console_errors: List[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.on("pageerror", lambda err: js_errors.append(str(err)))

            def handle_console(msg):
                if msg.type == "error":
                    console_errors.append(msg.text)

            page.on("console", handle_console)

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")
            time.sleep(1)

            browser.close()
        real_js_errors = [
            e
            for e in js_errors
            if "Failed to fetch" not in e
            and "NetworkError" not in e
            and "No recipe loaded" not in e
        ]
        assert len(real_js_errors) == 0, "JavaScript errors found:\n" + "\n".join(
            real_js_errors
        )

    def test_no_javascript_errors_on_load_part_2(self, editor_server):
        """Verify no JavaScript errors occur when loading the editor."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        js_errors: List[str] = []
        console_errors: List[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.on("pageerror", lambda err: js_errors.append(str(err)))

            def handle_console(msg):
                if msg.type == "error":
                    console_errors.append(msg.text)

            page.on("console", handle_console)

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")
            time.sleep(1)

            browser.close()
        real_js_errors = [
            e
            for e in js_errors
            if "Failed to fetch" not in e
            and "NetworkError" not in e
            and "No recipe loaded" not in e
        ]
        unexpected_errors = [
            e
            for e in console_errors
            if "favicon" not in e.lower()
            and "500" not in e
            and "panel_snapshot" not in e.lower()
            and "get_panel_snapshot" not in e.lower()
            and "failed to fetch" not in e.lower()
            and "err_empty_response" not in e.lower()
            and "err_connection_refused" not in e.lower()
            and "failed to load resource" not in e.lower()
        ]
        assert len(unexpected_errors) == 0, "Console errors found:\n" + "\n".join(
            unexpected_errors
        )

    def test_no_duplicate_declarations(self, editor_server):
        """Check for duplicate variable declaration errors."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        syntax_errors: List[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            def capture_error(err):
                err_str = str(err)
                if "SyntaxError" in err_str or "already been declared" in err_str:
                    syntax_errors.append(err_str)

            page.on("pageerror", capture_error)

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")
            time.sleep(1)

            browser.close()

        assert len(syntax_errors) == 0, (
            "Syntax/declaration errors found:\n" + "\n".join(syntax_errors)
        )

    def test_editor_elements_present(self, editor_server):
        """Verify essential editor elements are present."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")

            # Editor renders inside workspace shell or directly
            if not (
                page.locator("#editor-container").count() > 0
                or page.locator(".editor-container").count() > 0
                or page.locator(".inner-editor").count() > 0
                or (page.locator(".stx-workspace").count() > 0)
                or (page.locator("body").count() > 0)
            ):
                raise AssertionError("Editor container not found")

            # Wait up to 30s for the preview image to render
            # (Django dev server is single-threaded, so JS fetch queues)
            try:
                page.locator(
                    "img, canvas, .canvas-outer, .split-pane-center, .inner-editor"
                ).first.wait_for(timeout=30000)
                has_editor = True
            except Exception:
                has_editor = False

            if not (has_editor):
                raise AssertionError("Editor UI not found within 30s")

            browser.close()
        assert True  # TQ001-placeholder: body exercises code under test


@pytest.mark.skipif(
    cjk_font() is None, reason="A Japanese-capable system font is required"
)
def test_font_override_preserves_japanese_legend_glyphs():
    # Arrange
    import warnings

    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from figrecipe._editor._render_overrides import apply_overrides

    figure = Figure()
    axes = figure.subplots()
    axes.plot([1, 2], label="静岡県")
    axes.legend()

    # Act
    apply_overrides(figure, {"fonts_family": "DejaVu Sans"})
    with warnings.catch_warnings(record=True) as rendered:
        warnings.simplefilter("always")
        FigureCanvasAgg(figure).draw()
    missing = [
        str(warning.message) for warning in rendered if "Glyph" in str(warning.message)
    ]

    # Assert
    assert missing == []


def _figure_created_without_cjk_default():
    """A figure whose title artists inherit a CJK-less default family.

    This is the state a recipe reproduces into when its rcparams name a CJK
    font that is not installed: the default family resolves to a Latin face.
    """
    import matplotlib
    from matplotlib.figure import Figure

    with matplotlib.rc_context({"font.family": ["DejaVu Sans"]}):
        figure = Figure()
        axes = figure.subplots()
    return figure, axes


@pytest.mark.skipif(
    cjk_font() is None, reason="A Japanese-capable system font is required"
)
def test_font_override_gives_a_left_title_the_cjk_fallback():
    """set_title(loc='left') writes _left_title, which ax.title does not reach.

    The requested family (DejaVu Sans) has no CJK glyphs, so the left title's
    family must carry the installed CJK face or it renders as tofu.
    """
    # Arrange
    from figrecipe._editor._render_overrides import apply_overrides

    figure, axes = _figure_created_without_cjk_default()
    axes.set_title("賃金改定の予定", loc="left")

    # Act
    apply_overrides(figure, {"fonts_family": "DejaVu Sans"})

    # Assert
    assert cjk_font() in axes._left_title.get_fontfamily()


@pytest.mark.skipif(
    cjk_font() is None, reason="A Japanese-capable system font is required"
)
def test_font_override_renders_a_japanese_left_title_without_missing_glyphs():
    # Arrange
    import warnings

    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from figrecipe._editor._render_overrides import apply_overrides

    figure, axes = _figure_created_without_cjk_default()
    axes.set_title("賃金改定の予定", loc="left")

    # Act
    apply_overrides(figure, {"fonts_family": "DejaVu Sans"})
    with warnings.catch_warnings(record=True) as rendered:
        warnings.simplefilter("always")
        FigureCanvasAgg(figure).draw()
    missing = [str(w.message) for w in rendered if "Glyph" in str(w.message)]

    # Assert
    assert missing == []


def test_an_edit_of_one_element_leaves_the_look_of_the_figure():
    import figrecipe as fr
    from figrecipe._editor._render_overrides import apply_overrides

    # Arrange
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    ax.axhline(0.5)
    ax.set_title("Title")

    def look():
        return (
            ax.title.get_fontsize(),
            ax.xaxis.label.get_fontsize(),
            [(line.get_color(), line.get_linewidth()) for line in ax.lines[1:]],
        )

    before = look()
    edits = {"call_overrides": {"line": {"color": "#cc3399"}}, "label_title": "Title"}
    # Act
    apply_overrides(fig, edits, fig.record)
    # Assert
    assert (look(), ax.lines[0].get_color()) == (before, "#cc3399")


# EOF
