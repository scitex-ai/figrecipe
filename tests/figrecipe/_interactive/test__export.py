"""Tests for figrecipe.io.save_html (interactive HTML export).

Real figures, real files. The browser tests drive the saved page in Chromium and are
skipped only when Playwright or its browser is not installed; the CI job that has one sets
FIGRECIPE_BROWSER_REQUIRED, and there it is a failure.
"""

import json
import os
import re
from html import unescape

import matplotlib.pyplot as plt
import numpy as np
import pytest

import figrecipe as fr
from figrecipe.io import html_fragment, save_html

TAU = 30.0


def _data(html: str) -> dict:
    m = re.search(r'class="fr-ov"[^>]*data-fr="([^"]*)"', html)
    return json.loads(unescape(m.group(1)))


def _fig():
    fig, ax = fr.subplots()
    x = np.linspace(0, 100, 201)
    ax.plot(x, 2 * x, label="double")
    ax.plot(x, x, "--", label="same")
    ax.axhline(0, color="black")  # two points at the axes edges: no series to read
    return fig, ax


def _lines(tmp_path):
    fig, _ = _fig()
    d = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))
    return {ln["label"]: ln for ln in d["axes"][0]["lines"]}


def test_page_has_figure_overlay_and_script(tmp_path):
    # Arrange
    fig, _ = _fig()
    # Act
    html = save_html(fig, tmp_path / "f.html", title="T").read_text(encoding="utf-8")
    # Assert
    assert all(
        s in html
        for s in (
            "<title>T</title>",
            'class="fr-base"',
            'id="fr-ax-0"',
            "<script>",
            "fr-ov",
        )
    )


def test_labelled_lines_are_embedded(tmp_path):
    # Arrange
    # Act
    lines = _lines(tmp_path)
    # Assert
    assert {"double", "same"} <= set(lines)


def test_line_data_round_trips(tmp_path):
    # Arrange
    # Act
    dbl = _lines(tmp_path)["double"]
    # Assert
    assert (dbl["x"][0], dbl["y"][-1]) == (0.0, pytest.approx(200.0))


def test_dashed_style_is_kept(tmp_path):
    # Arrange
    # Act
    lines = _lines(tmp_path)
    # Assert
    assert (lines["same"]["dash"], lines["double"]["dash"]) == (True, False)


def test_axis_table_follows_a_function_scale(tmp_path):
    # Arrange
    fig, ax = _fig()
    ax.set_xscale(
        "function",
        functions=(
            lambda u: np.log1p(np.maximum(u, 0) / TAU),
            lambda v: TAU * np.expm1(v),
        ),
    )
    ax.set_xlim(0, 100)
    # Act
    xt = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))["axes"][
        0
    ]["xt"]
    # Assert
    frac, data = np.array(xt).T
    assert np.allclose(frac, np.log1p(data / TAU) / np.log1p(100 / TAU), atol=1e-4)


def test_long_lines_are_thinned(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.plot(np.arange(20000.0), -np.arange(20000.0))
    # Act
    ln = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))["axes"][
        0
    ]["lines"][0]
    # Assert
    assert len(ln["x"]) < 6000


def test_thinning_keeps_both_sides_of_a_step(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    x = np.arange(20000.0)
    y = -x.copy()
    y[12345:] += 1e6
    ax.plot(x, y)
    # Act
    ln = _data(save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8"))["axes"][
        0
    ]["lines"][0]
    # Assert
    assert {12344.0, 12345.0} <= set(ln["x"])


def test_unknown_format_is_refused(tmp_path):
    # Arrange
    fig, _ = _fig()
    # Act
    # Assert
    with pytest.raises(ValueError):
        save_html(fig, tmp_path / "f.html", y_format="nope")


def test_date_format_needs_an_origin(tmp_path):
    # Arrange
    fig, _ = _fig()
    # Act
    # Assert
    with pytest.raises(ValueError):
        save_html(fig, tmp_path / "f.html", x_format="date")


def test_fragment_embeds_without_body(tmp_path):
    # Arrange
    fig, _ = _fig()
    # Act
    frag = html_fragment(save_html(fig, tmp_path / "f.html"))
    # Assert
    assert (
        frag.startswith("<style>") and 'class="fr-wrap"' in frag and "<body" not in frag
    )


# ---------------------------------------------------------------- in the browser
@pytest.fixture
def page(tmp_path):
    fig, _ = _fig()
    yield from _opened(save_html(fig, tmp_path / "f.html"))


def _opened(path):
    sync_api = pytest.importorskip("playwright.sync_api")
    pw = sync_api.sync_playwright().start()
    try:
        browser = pw.chromium.launch()
    except Exception as e:  # no browser binary installed
        pw.stop()
        missing = (
            pytest.fail if os.environ.get("FIGRECIPE_BROWSER_REQUIRED") else pytest.skip
        )
        missing(f"Chromium for Playwright is not available: {e}")
    pg = browser.new_page(viewport={"width": 900, "height": 700})
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(path.as_uri())
    pg.box = pg.evaluate(
        "() => { const s = document.querySelector('svg.fr-base'), r = s.getBoundingClientRect(),"
        " b = s.getElementById('fr-ax-0').getBBox(), v = s.viewBox.baseVal;"
        " const k = r.width / v.width; return {x: r.x + b.x * k, y: r.y + b.y * k, w: b.width * k, h: b.height * k}; }"
    )
    yield pg
    browser.close()
    pw.stop()


def _at(pg, fx, fy):
    return pg.box["x"] + pg.box["w"] * fx, pg.box["y"] + pg.box["h"] * fy


def _drag(pg, a, b):
    pg.mouse.dblclick(*_at(pg, 0.5, 0.5))  # start from the unzoomed figure
    pg.mouse.move(*_at(pg, *a))
    pg.mouse.down()
    pg.mouse.move(*_at(pg, *b), steps=5)
    pg.mouse.up()


def _zoomed_children(pg):
    return pg.locator("svg.fr-ov").evaluate(
        "s => s.querySelector('g').childElementCount"
    )


def test_hover_shows_every_labelled_line(page):
    # Arrange
    page.mouse.dblclick(*_at(page, 0.5, 0.5))
    # Act
    page.mouse.move(*_at(page, 0.5, 0.5))
    # Assert
    tip = page.locator("svg.fr-ov").evaluate("s => s.querySelector('text').textContent")
    assert "double" in tip and "same" in tip


def test_flat_drag_zooms(page):
    # Arrange
    # Act
    _drag(page, (0.2, 0.5), (0.4, 0.5))
    # Assert
    assert _zoomed_children(page) > 5


def test_double_click_resets(page):
    # Arrange
    _drag(page, (0.2, 0.5), (0.4, 0.5))
    # Act
    page.mouse.dblclick(*_at(page, 0.3, 0.5))
    # Assert
    assert _zoomed_children(page) == 0


def test_box_drag_sets_the_y_range(page):
    # Arrange: a box in the upper half, where every y is positive
    # Act
    _drag(page, (0.5, 0.2), (0.9, 0.45))
    # Assert
    ticks = page.locator("svg.fr-ov").evaluate(
        "s => [...s.querySelector('g').querySelectorAll('text')].map(t => t.textContent)"
    )
    nums = [
        float(t.replace(",", "")) for t in ticks if re.fullmatch(r"-?[\d,]+(\.\d+)?", t)
    ]
    assert nums and min(nums) > 0


def test_page_runs_without_errors(page):
    # Arrange
    # Act
    _drag(page, (0.2, 0.5), (0.4, 0.5))
    # Assert
    assert page.errors == []


def _embedded_lines(fig, path):
    return _data(save_html(fig, path).read_text(encoding="utf-8"))["axes"][0]["lines"]


def test_a_line_over_dates_is_embedded(tmp_path):
    # Arrange
    import datetime

    fig, ax = fr.subplots()
    days = [datetime.date(2026, 12, day) for day in (1, 2, 3)]
    ax.plot(days, [1, 2, 3])
    # Act
    lines = _embedded_lines(fig, tmp_path / "f.html")
    # Assert
    assert [b - a for a, b in zip(lines[0]["x"], lines[0]["x"][1:])] == [1.0, 1.0]


def test_a_reference_line_is_no_series(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.plot([0, 5, 10], [1, 2, 3])
    ax.axhline(2)
    # Act
    lines = _embedded_lines(fig, tmp_path / "f.html")
    # Assert
    assert [line["y"] for line in lines] == [[1.0, 2.0, 3.0]]


def _embedded_ends(fig, path, which):
    """Data values at both ends of the first axis, as the page's pointer reads them."""
    table = _data(save_html(fig, path).read_text(encoding="utf-8"))["axes"][0][which]
    return table[0][1], table[-1][1]


@pytest.mark.parametrize(("which", "limits"), [("xt", "get_xlim"), ("yt", "get_ylim")])
@pytest.mark.parametrize(
    "settings",
    [{}, {"aspect": "equal", "adjustable": "datalim"}],
    ids=["plain", "equal_aspect"],
)
def test_a_figure_never_drawn_before_gets_the_values_of_its_axes(
    tmp_path, which, limits, settings
):
    """The limits exist only once matplotlib has drawn; before, every axis reads 0 to 1."""
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([0, 10, 20, 30], [5, 7, 6, 9])
    ax.set(**settings)
    # Act
    ends = _embedded_ends(fig, tmp_path / "f.html", which)
    # Assert
    assert ends == pytest.approx(getattr(ax, limits)())


SCALES = {
    "linear": {},
    "log_y": {"yscale": "log"},
    "log_x": {"xscale": "log"},
    "log_both": {"xscale": "log", "yscale": "log"},
    "symlog_y": {"yscale": "symlog"},
    "log_y_cut": {"yscale": "log", "ylim": (100, 2000)},
    "log_x_turned": {"xscale": "log", "xlim": (3.2, 1.9)},
}


@pytest.fixture(params=SCALES.values(), ids=SCALES)
def steep(request, tmp_path):
    """A line with two points far apart, opened in the browser."""
    fig, ax = plt.subplots()
    ax.plot([2, 3], [10, 10000], label="steep", gid="drawn")
    ax.set(**request.param)
    yield from _opened(save_html(fig, tmp_path / "f.html"))
    plt.close(fig)


# The height of the drawn line where the pointer's guide stands, and of the marker.
HEIGHTS = """() => {
  const path = document.querySelector('#drawn path'), ov = document.querySelector('svg.fr-ov');
  const X = +ov.querySelector('line').getAttribute('x1'), n = path.getTotalLength();
  const at = s => path.getPointAtLength(s), up = at(n).x > at(0).x;
  let lo = 0, hi = n;
  for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if ((at(m).x < X) === up) lo = m; else hi = m; }
  return [+ov.querySelector('circle').getAttribute('cy'), at(lo).y]; }"""


def test_the_marker_stands_on_the_drawn_line(steep):
    # Arrange
    # Act
    steep.mouse.move(*_at(steep, 0.6, 0.5))
    marker, line = steep.evaluate(HEIGHTS)
    # Assert
    assert marker == pytest.approx(line, abs=0.5)


@pytest.mark.parametrize("scale, value", [("log_y", 316.2), ("log_x", 5005)])
def test_the_value_is_that_of_the_drawn_line(tmp_path, scale, value):
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([2, 3], [10, 10000], label="steep")
    ax.set(xlim=(2, 3), ylim=(10, 10000), **SCALES[scale])
    for pg in _opened(save_html(fig, tmp_path / "f.html")):
        # Act
        pg.mouse.move(*_at(pg, 0.5, 0.5))
        shown = pg.locator("svg.fr-ov tspan").last.text_content()
    # Assert
    assert float(shown.split()[-1].replace(",", "")) == pytest.approx(value, rel=0.02)


def test_no_marker_where_the_line_leaves_the_axes(tmp_path):
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([2, 3], [10, 10000], label="steep")
    ax.set(yscale="log", xlim=(2, 3), ylim=(100, 2000))
    for pg in _opened(save_html(fig, tmp_path / "f.html")):
        # Act
        pg.mouse.move(*_at(pg, 0.1, 0.5))
        found = pg.locator("svg.fr-ov circle").count()
    # Assert
    assert found == 0


def test_a_value_a_log_axis_cannot_show_keeps_the_page_readable(tmp_path):
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([1, 2, 3], [0, 10, 100], label="from zero")
    ax.set_yscale("log", nonpositive="mask")
    # Act
    html = save_html(fig, tmp_path / "f.html").read_text(encoding="utf-8")
    # Assert
    assert "NaN" not in re.search(r'data-fr="([^"]*)"', html).group(1)


def test_the_box_and_the_zoomed_numbers_are_sans_serif(page):
    # Arrange
    _drag(page, (0.2, 0.5), (0.4, 0.5))
    # Act
    families = page.locator("svg.fr-ov text").evaluate_all(
        "all => [...new Set(all.map(t => getComputedStyle(t).fontFamily.split(',').pop().trim()))]"
    )
    # Assert
    assert families == ["sans-serif"]


@pytest.mark.parametrize(
    "plot_method, args, options, at",
    [
        ("scatter", ([2, 8], [3, 8]), {}, (0.2, 0.7)),
        ("bar", ([2, 8], [3, 8]), {}, (0.2, 0.85)),
        ("barh", ([3, 8], [2, 8]), {}, (0.1, 0.7)),
        ("errorbar", ([2, 8], [3, 8]), {"yerr": [1, 2], "fmt": "o"}, (0.2, 0.7)),
    ],
    ids=["scatter", "bar", "barh", "errorbar"],
)
def test_discrete_artists_report_labelled_hover_values(
    tmp_path, plot_method, args, options, at
):
    # Arrange
    fig, ax = plt.subplots()
    ax.set(xlim=(0, 10), ylim=(0, 10), xlabel="Time [h]", ylabel="Height [m]")
    getattr(ax, plot_method)(*args, label="Signal", **options)
    # Act
    for pg in _opened(save_html(fig, tmp_path / "f.html")):
        pg.mouse.move(*_at(pg, *at))
        rows = pg.locator("svg.fr-ov tspan").all_text_contents()
    plt.close(fig)
    # Assert
    assert rows == [
        "Time [h] 2",
        "Signal 3",
    ]


def test_labelled_axis_names_the_cursor_value(tmp_path):
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([0, 10], [0, 10], label="Signal")
    ax.set(xlim=(0, 10), ylim=(0, 10), xlabel="Time [h]")
    # Act
    for pg in _opened(save_html(fig, tmp_path / "labelled.html")):
        pg.mouse.move(*_at(pg, 0.5, 0.5))
        shown = pg.locator("svg.fr-ov tspan").first.text_content()
    plt.close(fig)
    # Assert
    assert shown.startswith("Time [h] ")


def test_hover_preserves_trailing_zeroes_in_integer_values(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.scatter([1000], [2000], label="Signal")
    ax.set(xlim=(0, 2000), ylim=(0, 4000), xlabel="Time [h]")
    # Act
    for pg in _opened(save_html(fig, tmp_path / "integer.html")):
        pg.mouse.move(*_at(pg, 0.5, 0.5))
        rows = pg.locator("svg.fr-ov tspan").all_text_contents()
    plt.close(fig.fig)
    # Assert
    assert rows == ["Time [h] 1000", "Signal 2000"]


def test_clipped_bar_preserves_the_underlying_line_readout(tmp_path):
    # Arrange
    fig, ax = plt.subplots()
    ax.plot([0, 10], [0, 10], label="Line")
    ax.bar([0], [3], width=6, label="Bar")
    ax.set(xlim=(1, 10), ylim=(0, 10), xlabel="Time")
    # Act
    for pg in _opened(save_html(fig, tmp_path / "clipped.html")):
        pg.mouse.move(*_at(pg, 1 / 9, 0.8))
        rows = pg.locator("svg.fr-ov tspan").all_text_contents()
    plt.close(fig)
    # Assert
    assert (
        rows[0].startswith("Time "),
        float(rows[0].split()[-1]),
        float(rows[1].split()[-1]),
        rows[2],
    ) == (
        True,
        pytest.approx(2, abs=0.03),
        pytest.approx(2, abs=0.03),
        "Bar 3 (Time 0)",
    )
