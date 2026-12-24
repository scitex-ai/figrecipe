"""Tests for figrecipe.io.save_html (interactive HTML export).

Real figures, real files. The browser test drives the saved page in Chromium and is
skipped only when Playwright or its browser is not installed.
"""

import json
import re
from html import unescape

import numpy as np
import pytest

import figrecipe as fr
from figrecipe.io import html_fragment, save_html


def _data(html: str) -> dict:
    m = re.search(r'class="fr-ov"[^>]*data-fr="([^"]*)"', html)
    assert m, "overlay with data-fr missing"
    return json.loads(unescape(m.group(1)))


def _fig(xscale=None):
    fig, ax = fr.subplots()
    x = np.linspace(0, 100, 201)
    ax.plot(x, 2 * x, label="double")
    ax.plot(x, x, "--", label="same")
    ax.axhline(0, color="k")  # two points at the axes edges: no series to read
    if xscale:
        ax.set_xscale(*xscale)
    return fig, ax


def test_save_html_writes_page_with_figure_overlay_and_script(tmp_path):
    fig, _ = _fig()
    out = save_html(fig, tmp_path / "f.html", title="T")
    html = out.read_text(encoding="utf-8")
    assert "<title>T</title>" in html
    assert 'class="fr-base"' in html and 'id="fr-ax-0"' in html
    assert "<script>" in html and "fr-ov" in html


def test_lines_are_embedded_with_style_and_labels(tmp_path):
    fig, _ = _fig()
    d = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))
    lines = d["axes"][0]["lines"]
    labels = [ln["label"] for ln in lines]
    assert "double" in labels and "same" in labels
    dbl = lines[labels.index("double")]
    assert dbl["x"][0] == 0 and dbl["y"][-1] == pytest.approx(200)
    assert lines[labels.index("same")]["dash"] is True
    assert dbl["dash"] is False


def test_axis_table_maps_position_to_data_on_a_function_scale(tmp_path):
    tau = 30.0
    fig, ax = _fig()
    ax.set_xscale("function", functions=(lambda u: np.log1p(np.maximum(u, 0) / tau), lambda v: tau * np.expm1(v)))
    ax.set_xlim(0, 100)
    d = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))
    xt = d["axes"][0]["xt"]
    fr_, data = np.array(xt).T
    assert np.all(np.diff(data) > 0)  # monotone
    expect = np.log1p(data / tau) / np.log1p(100 / tau)
    assert np.allclose(fr_, expect, atol=1e-4)


def test_long_lines_are_thinned_but_keep_both_sides_of_a_jump(tmp_path):
    fig, ax = fr.subplots()
    x = np.arange(20000.0)
    y = -x.copy()
    y[12345:] += 1e6  # one step
    ax.plot(x, y)
    d = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))
    ln = d["axes"][0]["lines"][0]
    assert len(ln["x"]) < 6000
    assert 12344.0 in ln["x"] and 12345.0 in ln["x"]


def test_bad_format_is_refused(tmp_path):
    fig, _ = _fig()
    with pytest.raises(ValueError):
        save_html(fig, tmp_path / "f.html", y_format="nope")
    with pytest.raises(ValueError):
        save_html(fig, tmp_path / "f.html", x_format="date")


def test_fragment_can_be_embedded(tmp_path):
    fig, _ = _fig()
    frag = html_fragment(save_html(fig, tmp_path / "f.html"))
    assert frag.startswith("<style>") and 'class="fr-wrap"' in frag and "<script>" in frag
    assert "<body" not in frag


def test_in_browser_hover_zoom_and_reset(tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    fig, _ = _fig()
    page_path = save_html(fig, tmp_path / "f.html")
    try:
        with sync_api.sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 900, "height": 700})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(page_path.as_uri())
            ov = page.locator("svg.fr-ov")
            box = page.evaluate(
                "() => { const s = document.querySelector('svg.fr-base'), r = s.getBoundingClientRect(),"
                " b = s.getElementById('fr-ax-0').getBBox(), v = s.viewBox.baseVal;"
                " const k = r.width / v.width; return {x: r.x + b.x * k, y: r.y + b.y * k, w: b.width * k, h: b.height * k}; }"
            )
            X = lambda f: box["x"] + box["w"] * f  # noqa: E731
            Y = box["y"] + box["h"] * 0.5
            page.mouse.move(X(0.5), Y)
            tip = ov.evaluate("s => s.querySelector('text').textContent")
            assert "double" in tip and "same" in tip
            page.mouse.move(X(0.2), Y)
            page.mouse.down()
            page.mouse.move(X(0.4), Y, steps=5)
            page.mouse.up()
            n_zoom = ov.evaluate("s => s.querySelector('g').childElementCount")
            assert n_zoom > 5
            page.mouse.dblclick(X(0.3), Y)
            assert ov.evaluate("s => s.querySelector('g').childElementCount") == 0
            # a box drag also sets the y range: the lowest y tick in the zoomed view is above 0
            Yt, Yb = box["y"] + box["h"] * 0.2, box["y"] + box["h"] * 0.45
            page.mouse.move(X(0.5), Yt)
            page.mouse.down()
            page.mouse.move(X(0.9), Yb, steps=5)
            page.mouse.up()
            ticks = ov.evaluate(
                "s => [...s.querySelector('g').querySelectorAll('text')].map(t => t.textContent)"
            )
            nums = [float(t.replace(",", "")) for t in ticks if t.replace(",", "").replace(".", "").replace("-", "").isdigit()]
            assert nums and min(nums) > 0
            assert errors == []
            browser.close()
    except Exception as e:  # no browser binary installed
        if "Executable doesn't exist" in str(e):
            pytest.skip("Chromium for Playwright is not installed")
        raise
