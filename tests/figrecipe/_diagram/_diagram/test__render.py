"""Smoke import mirror for figrecipe._diagram._diagram._render.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""


import os
import warnings

import matplotlib as mpl
import matplotlib.pyplot as plt
import pytest

from figrecipe import Diagram
from figrecipe.styles._fonts import CJK_FONT_ENV, cjk_font, reset_cjk_font_cache


def test_import__diagram__diagram__render_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = 'figrecipe._diagram._diagram._render'
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def fallback_override():
    """Use a real bundled face for a portable per-glyph fallback control."""
    previous = os.environ.get(CJK_FONT_ENV)
    os.environ[CJK_FONT_ENV] = "DejaVu Sans"
    reset_cjk_font_cache()
    yield "DejaVu Sans"
    if previous is None:
        os.environ.pop(CJK_FONT_ENV, None)
    else:
        os.environ[CJK_FONT_ENV] = previous
    reset_cjk_font_cache()


def _labeled_diagram(japanese=False):
    title, first, second, label = (
        ("日本語", "入力", "出力", "変換") if japanese
        else ("Flow", "Input", "Output", "Convert")
    )
    diagram = Diagram(title=title, width_mm=170, height_mm=90)
    diagram.add_box("input", first, shape="box", x_mm=40, y_mm=37,
                    width_mm=35, height_mm=26, padding_mm=3)
    diagram.add_box("output", second, shape="box", x_mm=125, y_mm=37,
                    width_mm=35, height_mm=26, padding_mm=3)
    diagram.add_container("group", title="Group" if not japanese else "工程",
                          children=["input", "output"], x_mm=82.5, y_mm=44,
                          width_mm=155, height_mm=65)
    diagram.add_arrow("input", "output", label=label, label_offset_mm=(0, 6))
    return diagram


@pytest.fixture
def fallback_render(fallback_override):
    # STIXSizeOneSym really lacks these Latin glyphs; no font lookup is mocked.
    with mpl.rc_context({"font.family": ["serif"],
                         "font.serif": ["STIXSizeOneSym"],
                         "font.sans-serif": ["STIXSizeOneSym"]}):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            fig, ax = _labeled_diagram().render()
            fig.canvas.draw()
        yield ax, caught
        plt.close(fig)


def test_standalone_text_uses_fallback_without_recording_subplots(fallback_render):
    # Arrange
    ax, _ = fallback_render
    # Act
    families = [text.get_fontfamily() for text in ax.texts if text.get_text()]
    # Assert
    assert all("DejaVu Sans" in family for family in families)


def test_standalone_fallback_draw_has_no_missing_glyphs(fallback_render):
    # Arrange
    _, caught = fallback_render
    # Act
    missing = [str(w.message) for w in caught if "missing from font" in str(w.message)]
    # Assert
    assert missing == []


def test_standalone_keeps_original_generic_family_choices(fallback_render):
    # Arrange
    ax, _ = fallback_render
    expected = {"Input": "sans-serif", "Output": "sans-serif", "Convert": "serif",
                "Flow": "serif", "Group": "serif"}
    # Act
    first = {text.get_text(): text.get_fontfamily()[0] for text in ax.texts}
    # Assert
    assert first == expected


def test_standalone_render_does_not_change_global_fonts(fallback_override):
    # Arrange
    before = {key: list(mpl.rcParams[key]) for key in
              ("font.family", "font.sans-serif", "font.serif", "font.monospace")}
    # Act
    fig, _ = _labeled_diagram().render()
    after = {key: list(mpl.rcParams[key]) for key in before}
    plt.close(fig)
    # Assert
    assert after == before


@pytest.fixture
def installed_cjk():
    reset_cjk_font_cache()
    family = cjk_font()
    if family is None:
        pytest.skip("No installed CJK family: real Japanese render is unverified here")
    return family


def test_standalone_japanese_labels_draw_with_installed_cjk_font(installed_cjk):
    # Arrange
    # The real font precondition lives in the fixture; no lookup is mocked.
    # Act
    with mpl.rc_context(mpl.rcParamsDefault), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig, _ = _labeled_diagram(japanese=True).render()
        fig.canvas.draw()
    missing = [str(w.message) for w in caught if "missing from font" in str(w.message)]
    plt.close(fig)
    # Assert
    assert missing == []


def test_native_graph_nodes_edges_and_title_use_the_same_fallback(fallback_override):
    # Arrange
    from figrecipe._diagram._shared._native_render import DiagramRenderer
    from figrecipe._diagram._shared._schema import DiagramSpec, EdgeSpec, NodeSpec

    spec = DiagramSpec(title="Flow", nodes=[NodeSpec("a", "Input"), NodeSpec("b", "Output")],
                       edges=[EdgeSpec("a", "b", label="Convert")])
    # Act
    fig, ax = DiagramRenderer(spec).render()
    families = [text.get_fontfamily() for text in [ax.title, *ax.texts] if text.get_text()]
    plt.close(fig)
    # Assert
    assert all("DejaVu Sans" in family for family in families)


def test_plain_codeblock_keeps_monospace_before_fallback(fallback_override):
    # Arrange
    diagram = Diagram(width_mm=70, height_mm=45)
    diagram.add_box("code", "Code", content=["body"], shape="codeblock",
                    x_mm=35, y_mm=22, width_mm=60, height_mm=38, padding_mm=3)
    # Act
    fig, ax = diagram.render()
    family = next(text.get_fontfamily() for text in ax.texts if text.get_text() == "body")
    plt.close(fig)
    # Assert
    assert family == ["monospace", "DejaVu Sans"]


def test_original_font_config_family_value_is_preserved(fallback_override):
    # Arrange
    from figrecipe._diagram._shared._styles_native import FONT_CONFIG, resolve_font_config

    expected = FONT_CONFIG["family"]
    # Act
    family = resolve_font_config()["family"]
    # Assert
    assert family == expected


def test_a_steep_arrow_starts_at_its_source_anchor_height():
    # Arrange: a source far above its target; the tail used to slide down the
    # line (total_perp / |cos|, up to a quarter of its length), off its box.
    from matplotlib.figure import Figure
    from matplotlib.patches import FancyArrowPatch

    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=120, height_mm=160)
    diagram.add_box("src", "S", x_mm=20, y_mm=140, width_mm=30, height_mm=12)
    diagram.add_box("tgt", "T", x_mm=80, y_mm=20, width_mm=30, height_mm=12)
    diagram.add_arrow("src", "tgt", source_anchor="right", target_anchor="left")
    ax = Figure().add_subplot()
    # Act
    diagram.render(ax, validate=False)
    arrow = next(p for p in ax.patches if isinstance(p, FancyArrowPatch))
    (_x0, y0), _end = arrow._posA_posB
    # Assert
    assert abs(y0 - 140) < 0.5


# ── arrows between neighbouring rows and columns ─────────────────────────────

_BOX = {"width_mm": 30, "height_mm": 10}
_GAPS = [1, 2, 4, 6, 20]
_SIDEWAYS = [0, 35, -35]
_ANCHORS = [("top", "bottom"), ("bottom", "top"), ("right", "left"), ("left", "right")]
_NORMALS = {"top": (0, 1), "bottom": (0, -1), "right": (1, 0), "left": (-1, 0)}


def _arrow_ends(anchors, gap, sideways, drawn=True, **arrow):
    """(start, end), each as (mm along the source's normal, mm sideways).

    0 is the source's side and ``gap`` the target's side. The end of the line and
    the tip of the head are read from the paths matplotlib draws, so its own
    shortening is included; ``drawn=False`` gives the ends as figrecipe set them.
    """
    from matplotlib.patches import FancyArrowPatch

    nx, ny = _NORMALS[anchors[0]]
    reach = gap + (_BOX["width_mm"] if nx else _BOX["height_mm"])
    diagram = Diagram(width_mm=200, height_mm=200)
    diagram.add_box("a", "A", x_mm=100, y_mm=100, **_BOX)
    diagram.add_box("b", "B", x_mm=100 + nx * reach + abs(ny) * sideways,
                    y_mm=100 + ny * reach + abs(nx) * sideways, **_BOX)
    diagram.add_arrow("a", "b", *anchors, **arrow)
    fig, ax = diagram.render(validate=False)
    fig.canvas.draw()
    patch = next(p for p in ax.patches if isinstance(p, FancyArrowPatch))
    (shaft, head), _fillable = patch._get_path_in_displaycoord()
    ends = [shaft.vertices[0], head.vertices[1]]
    line = ax.transData.inverted().transform(ends) if drawn else patch._posA_posB
    plt.close(fig)
    half = _BOX["width_mm"] / 2 if nx else _BOX["height_mm"] / 2
    return [((x - 100) * nx + (y - 100) * ny - half,
             (x - 100) * abs(ny) + (y - 100) * abs(nx)) for x, y in line]


@pytest.mark.parametrize("sideways", _SIDEWAYS)
@pytest.mark.parametrize("gap", _GAPS)
@pytest.mark.parametrize("anchors", _ANCHORS)
def test_an_arrow_starts_near_its_source_and_ends_near_its_target(anchors, gap, sideways):
    # Arrange: matplotlib keeps the tip 0.35 mm back, whatever the gap.
    allowed = min(0.35 * gap + 0.4, 3.1)
    # Act
    (start, _), (end, _) = _arrow_ends(anchors, gap, sideways)
    # Assert
    assert -1e-6 <= start <= allowed and -1e-6 <= gap - end <= allowed


@pytest.mark.parametrize("sideways", _SIDEWAYS)
@pytest.mark.parametrize("gap", _GAPS)
@pytest.mark.parametrize("anchors", _ANCHORS)
def test_an_arrow_runs_from_its_source_towards_its_target(anchors, gap, sideways):
    # Arrange
    # Act
    (start, _), (end, _) = _arrow_ends(anchors, gap, sideways, drawn=False)
    # Assert
    assert end - start >= 0.5 * gap - 1e-6


@pytest.mark.parametrize("anchors", _ANCHORS)
def test_an_arrow_with_a_large_gap_keeps_its_full_clearance(anchors):
    # Arrange: as 0.57.2 drew it. 1 mm clearance, 1 mm pad and 2 pt at each end;
    # matplotlib takes another 0.35 mm off so that the tip is not too long.
    expected = [2.71, 16.94]
    # Act
    ends = _arrow_ends(anchors, 20, 0)
    # Assert
    assert [along for along, _ in ends] == pytest.approx(expected, abs=0.05)


def test_the_margin_of_an_arrow_is_kept_where_the_gap_has_room():
    # Arrange
    expected = 4 + 2 * 25.4 / 72
    # Act
    (start, _), _end = _arrow_ends(("top", "bottom"), 20, 0, margin_mm=3)
    # Assert
    assert start == pytest.approx(expected, abs=0.05)


def test_facing_corners_keep_the_order_of_a_small_row_gap():
    # Arrange
    from figrecipe._diagram._diagram._render import _arrow_end_offsets

    start, end = (0.0, 0.0), (40.0, 2.0)
    # Act
    src_off, tgt_off, _ = _arrow_end_offsets(start, end, "top-right", "bottom-left", 2.0)
    # Assert
    assert end[1] + tgt_off[1] > start[1] + src_off[1]


def test_an_arrow_between_two_centres_steps_along_its_line():
    # Arrange
    from figrecipe._diagram._diagram._render import _arrow_end_offsets

    # Act
    src_off, _, _ = _arrow_end_offsets((0, 0), (30, 40), "center", "center", 2.0)
    # Assert
    assert src_off == pytest.approx((1.2, 1.6))
