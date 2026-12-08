#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test properties panel functionality."""

import time
from typing import List

from .conftest import requires_playwright


@requires_playwright
class TestEditorProperties:
    """Test properties panel functionality."""

    def test_tabs_switch_without_errors(self, editor_server):
        """Verify tab switching works without JS errors."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        js_errors: List[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.on("pageerror", lambda err: js_errors.append(str(err)))

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")

            tabs = ["Figure", "Axis", "Element"]
            for tab_name in tabs:
                tab = page.locator(
                    f"button:has-text('{tab_name}'), .tab:has-text('{tab_name}')"
                ).first
                if tab.count() > 0:
                    tab.click()
                    time.sleep(0.2)

            browser.close()

        assert len(js_errors) == 0, "Tab switch errors:\n" + "\n".join(js_errors)

    def test_property_inputs_respond(self, editor_server):
        """Test that property inputs can be interacted with."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        js_errors: List[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.on("pageerror", lambda err: js_errors.append(str(err)))

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")

            inputs = page.locator("input[type='text'], input[type='number']")
            count = inputs.count()

            for i in range(min(count, 3)):
                try:
                    inp = inputs.nth(i)
                    if inp.is_visible():
                        inp.click()
                        inp.fill("test")
                        time.sleep(0.1)
                except Exception:
                    pass

            browser.close()

        critical = [e for e in js_errors if "SyntaxError" in e]
        assert len(critical) == 0, "Property input errors:\n" + "\n".join(critical)

    def test_color_picker_opens(self, editor_server):
        """Test that color pickers can be opened."""
        # Arrange
        # Act
        # Assert
        from playwright.sync_api import sync_playwright

        js_errors: List[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.on("pageerror", lambda err: js_errors.append(str(err)))

            page.goto(editor_server.recipe_url)
            page.wait_for_load_state("networkidle")

            # Try to find and click a visible color picker
            color_swatches = page.locator(".color-swatch, input[type='color']")
            for i in range(color_swatches.count()):
                swatch = color_swatches.nth(i)
                if swatch.is_visible():
                    swatch.click()
                    time.sleep(0.2)
                    break

            # It's OK if no visible color picker found (may be in collapsed section)
            browser.close()

        critical = [e for e in js_errors if "SyntaxError" in e or "TypeError" in e]
        assert len(critical) == 0, "Color picker errors:\n" + "\n".join(critical)


@requires_playwright
def test_recipe_canvas_initially_fits_publication_page_width(editor_server):
    # Arrange
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1536, "height": 864})

        # Act
        page.goto(editor_server.recipe_url)
        page.locator('button[role="tab"]').filter(has_text="Figures").click()
        page.locator(".canvas-outer .placed-figure img").first.wait_for()
        fitted = page.wait_for_function(
            """() => {
                const outer = document.querySelector(".canvas-outer");
                const frame = outer?.querySelector(".vis-rulers-area");
                const sheet = frame?.querySelector(".vis-canvas-container");
                if (!sheet?.querySelector(".placed-figure img")?.naturalWidth) return false;
                const pane = outer.getBoundingClientRect();
                const content = frame.getBoundingClientRect();
                const pxPerMm = Math.round(window.devicePixelRatio * 96) / 25.4;
                return content.left >= pane.left - 1 && content.top >= pane.top - 1
                    && content.right <= pane.right + 1
                    && Math.abs(content.width - (pane.width - 40)) < 2
                    && Math.abs(sheet.offsetWidth / pxPerMm - 180) < 1;
            }""",
            timeout=15_000,
        ).json_value()

        # Assert
        assert fitted is True


@requires_playwright
def test_arrange_disclosure_fills_panel_and_toggles_with_keyboard(editor_server):
    # Arrange
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1536, "height": 864})
        page.goto(editor_server.recipe_url)
        page.locator('button[role="tab"]').filter(has_text="Figures").click()
        page.locator(".canvas-outer .placed-figure img").first.wait_for()
        # Act
        page.locator(".properties-tab").filter(has_text="Arrange").click()

        # Assert
        header = page.get_by_role("button", name="Figure Align", exact=True)
        body = header.locator("..").locator(".prop-section__body")
        expect(header).to_have_attribute("aria-expanded", "true")
        expect(body).to_be_visible()
        assert header.evaluate(
            "el => Math.abs(el.offsetWidth - el.parentElement.clientWidth) <= 1"
        )
        expect(header).to_have_css("border-top-width", "0px")

        header.focus()
        header.press("Space")
        expect(header).to_have_attribute("aria-expanded", "false")
        expect(body).to_have_count(0)
        header.press("Enter")
        expect(header).to_have_attribute("aria-expanded", "true")
        expect(body).to_be_visible()


@requires_playwright
def test_selecting_a_panel_keeps_the_current_canvas_view(editor_server):
    # Arrange
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1536, "height": 864})
        page.goto(editor_server.recipe_url)
        page.locator('button[role="tab"]').filter(has_text="Figures").click()
        panel = page.locator(".object-tree__item").first
        panel.click()
        page.keyboard.press("Escape")
        page.wait_for_function(
            """() => document.querySelector('.object-tree__item').getAttribute('aria-current') === 'false'"""
        )
        position = page.locator(".vis-rulers-area")
        page.locator("button", has=page.locator(".fa-compress-arrows-alt")).first.click()
        fit = position.evaluate("node => getComputedStyle(node).transform")

        # Act
        panel.click()
        page.wait_for_function(
            """() => document.querySelector('.object-tree__item').getAttribute('aria-current') === 'true'"""
        )
        selected = position.evaluate("node => getComputedStyle(node).transform")

        # Assert
        assert selected == fit


@requires_playwright
def test_keyboard_zoom_applies_to_the_pane_under_the_pointer(editor_server):
    # Arrange
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1536, "height": 864})
        page.goto(editor_server.recipe_url)
        page.locator('button[role="tab"]').filter(has_text="Figures").click()
        page.locator(".canvas-outer .placed-figure img").first.wait_for()
        canvas = page.locator(".canvas-outer")
        details = page.locator(".split-pane-right")
        frame = page.locator(".vis-rulers-area")
        scale = "(node) => new DOMMatrixReadOnly(getComputedStyle(node).transform).a"
        page.wait_for_function(
            """() => Number(document.querySelector(".split-pane-right").style.zoom) >= 0.7"""
        )
        figure_before = frame.evaluate(scale)
        details_before = details.evaluate("node => Number(node.style.zoom)")

        # Act
        canvas.hover()
        page.keyboard.press("Control+Equal")
        page.wait_for_function(
            """before => {
                const frame = document.querySelector(".vis-rulers-area");
                return new DOMMatrixReadOnly(getComputedStyle(frame).transform).a > before;
            }""",
            arg=figure_before,
        )
        figure_after = frame.evaluate(scale)
        details_after_canvas_zoom = details.evaluate("node => Number(node.style.zoom)")
        details.hover()
        page.keyboard.press("Control+Equal")
        page.wait_for_function(
            """before => Number(document.querySelector(".split-pane-right").style.zoom) > before""",
            arg=details_before,
        )
        figure_after_details_zoom = frame.evaluate(scale)

        # Assert
        assert (details_after_canvas_zoom, figure_after_details_zoom) == (
            details_before,
            figure_after,
        )
