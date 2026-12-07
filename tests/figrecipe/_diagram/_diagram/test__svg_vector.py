"""SVG icons render as vector paths; unsupported SVGs fall back loudly."""

import pytest

_FA_LIKE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
    "<!--! licence comment -->"
    '<path d="M64 32C28.7 32 0 60.7 0 96l0 64c0 35.3 28.7 64 64 64l384 0'
    'c35.3 0 64-28.7 64-64l0-64c0-35.3-28.7-64-64-64L64 32z"/></svg>'
)
_MULTI = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24">'
    '<g transform="translate(2 2) scale(2)" fill="#ff0000">'
    '<rect x="0" y="0" width="5" height="5" rx="1"/>'
    '<circle cx="7" cy="7" r="2" fill="currentColor"/></g>'
    '<polyline points="0,0 4,4 8,0" fill="none" stroke="#00ff00" stroke-width="2"/>'
    '<line x1="0" y1="20" x2="20" y2="20" stroke="blue" style="stroke-linecap:round"/>'
    "</svg>"
)
_GRADIENT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    '<defs><linearGradient id="g"><stop offset="0" stop-color="red"/>'
    "</linearGradient></defs>"
    '<rect width="10" height="10" fill="url(#g)"/></svg>'
)
# Synthetic stroke-only artwork with a clip-path: an outlined disc whose
# strands are clipped to the disc, plus an unclipped tail with round caps.
_STROKE_CLIP = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
    "<title>yarn</title>"
    '<defs><clipPath id="disc"><circle cx="50" cy="50" r="30"/></clipPath></defs>'
    '<circle cx="50" cy="50" r="30" fill="none" stroke="#111111" stroke-width="5"/>'
    '<g clip-path="url(#disc)" fill="none" stroke="#111111" stroke-width="4" '
    'stroke-linecap="round">'
    '<path d="M0 40 C30 30 70 30 100 40"/><path d="M0 60 C30 50 70 50 100 60"/></g>'
    '<path d="M78 70 C88 72 92 80 90 88" fill="none" stroke="#111111" '
    'stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


@pytest.fixture
def stroke_clip_patches():
    """Draw the stroke+clip fixture into a 50 x 50 mm axes; return the patches."""
    import matplotlib.pyplot as plt

    from figrecipe._diagram._diagram._svg_vector import draw_svg_vector

    fig = plt.figure(figsize=(50 / 25.4, 50 / 25.4))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 50)
    ax.set_ylim(0, 50)
    draw_svg_vector(ax, _STROKE_CLIP.encode(), 25, 25, 20, 20, "#333333", 1.0)
    patches = list(ax.patches)
    plt.close(fig)
    return patches


def test_clip_path_is_applied_only_to_the_clipped_group(stroke_clip_patches):
    # Arrange
    patches = stroke_clip_patches
    # Act
    clipped = [p.get_clip_path() is not None for p in patches]
    # Assert
    assert clipped == [False, True, True, False]


def test_stroke_width_scales_with_the_icon_size(stroke_clip_patches):
    # Arrange: 5 user units in a 100-unit viewBox drawn 20 mm wide = 1 mm
    expected_pt = 1.0 * 72 / 25.4
    # Act
    width = stroke_clip_patches[0].get_linewidth()
    # Assert
    assert width == pytest.approx(expected_pt, rel=1e-6)


def test_stroke_caps_and_joins_are_kept(stroke_clip_patches):
    # Arrange
    tail = stroke_clip_patches[-1]
    # Act
    styles = (tail.get_capstyle(), tail.get_joinstyle())
    # Assert
    assert styles == ("round", "round")


def test_stroke_clip_icon_stays_vector_in_pdf(tmp_path):
    # Arrange
    from figrecipe.diagram import Diagram

    icon = tmp_path / "yarn.svg"
    icon.write_text(_STROKE_CLIP)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("y", str(icon), 25, 15, width_mm=12, height_mm=12)
    # Act
    out = diagram.save(tmp_path / "yarn.pdf", save_debug=False)
    # Assert
    assert b"/Subtype /Image" not in out.read_bytes()


@pytest.mark.parametrize(
    "variant, reason",
    [
        (
            _STROKE_CLIP.replace(
                'clipPath id="disc"',
                'clipPath id="disc" clipPathUnits="objectBoundingBox"',
            ),
            "clipPathUnits",
        ),
        (_STROKE_CLIP.replace("url(#disc)", "url(#missing)"), "clip-path"),
        (
            _STROKE_CLIP.replace(
                '<path d="M0 40', '<path clip-path="url(#disc)" d="M0 40'
            ),
            "nested",
        ),
    ],
)
def test_clip_paths_it_cannot_reproduce_are_rejected(variant, reason):
    # Arrange
    from figrecipe._diagram._diagram._svg_vector import UnsupportedSVGError, parse_svg

    # Act
    data = variant.encode()
    # Assert
    with pytest.raises(UnsupportedSVGError, match=reason):
        parse_svg(data, "black")


@pytest.fixture
def multi_shapes():
    from figrecipe._diagram._diagram._svg_vector import parse_svg

    return parse_svg(_MULTI.encode(), "#123456")


def test_parse_svg_uses_width_height_when_viewbox_is_absent(multi_shapes):
    # Arrange
    box, _shapes = multi_shapes
    # Act
    result = box
    # Assert
    assert result == (0.0, 0.0, 24.0, 24.0)


def test_parse_svg_keeps_explicit_fill_and_resolves_current_color(multi_shapes):
    # Arrange
    from matplotlib.colors import to_rgba

    _box, shapes = multi_shapes
    # Act
    fills = [s.fill for s in shapes[:2]]
    # Assert
    assert fills == [to_rgba("#ff0000"), to_rgba("#123456")]


def test_parse_svg_keeps_stroke_only_shapes_unfilled(multi_shapes):
    # Arrange
    from matplotlib.colors import to_rgba

    _box, shapes = multi_shapes
    # Act
    paint = (shapes[2].fill, shapes[2].stroke)
    # Assert
    assert paint == (None, to_rgba("#00ff00"))


def test_parse_svg_reads_inline_style_declarations(multi_shapes):
    # Arrange
    _box, shapes = multi_shapes
    # Act
    cap = shapes[3].capstyle
    # Assert
    assert cap == "round"


def test_parse_svg_applies_group_transforms(multi_shapes):
    # Arrange
    _box, shapes = multi_shapes
    # Act: translate(2 2) scale(2) maps the rect's far corner (5, 5) to (12, 12)
    right_edge = max(v[0] for v in shapes[0].vertices)
    # Assert
    assert right_edge == pytest.approx(12.0)


def test_draw_svg_vector_fits_the_artwork_into_the_icon_box():
    # Arrange
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch

    from figrecipe._diagram._diagram._svg_vector import draw_svg_vector

    fig, ax = plt.subplots(figsize=(50 / 25.4, 30 / 25.4))
    ax.set_xlim(0, 50)
    ax.set_ylim(0, 30)
    # Act
    draw_svg_vector(ax, _FA_LIKE.encode(), 25, 15, 10, 10, "#333333", 1.0)
    patch = next(p for p in ax.patches if isinstance(p, PathPatch))
    ext = (
        patch.get_path().transformed(patch.get_transform() - ax.transData).get_extents()
    )
    plt.close(fig)
    # Assert
    assert (ext.x0, ext.x1) == pytest.approx((20.0, 30.0))


@pytest.mark.parametrize(
    "svg, reason",
    [
        (_GRADIENT, "paint server"),
        ('<svg viewBox="0 0 1 1"><text>x</text></svg>', "<text>"),
        (
            '<svg viewBox="0 0 1 1"><path d="M0 0H1V1Z" fill-rule="evenodd"/></svg>',
            "even-odd",
        ),
        (
            '<svg viewBox="0 0 1 1"><path d="M0 0H1" stroke="red" stroke-dasharray="1"/></svg>',
            "dash",
        ),
    ],
)
def test_parse_svg_rejects_features_it_cannot_reproduce(svg, reason):
    # Arrange
    from figrecipe._diagram._diagram._svg_vector import UnsupportedSVGError, parse_svg

    # Act
    data = svg.encode()
    # Assert
    with pytest.raises(UnsupportedSVGError, match=reason):
        parse_svg(data, "black")


def test_plain_svg_icon_file_is_vector_in_pdf(tmp_path):
    # Arrange
    from figrecipe.diagram import Diagram

    icon = tmp_path / "server.svg"
    icon.write_text(_FA_LIKE)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("srv", str(icon), 25, 15, width_mm=10, height_mm=10)
    # Act
    out = diagram.save(tmp_path / "plain.pdf", save_debug=False)
    # Assert
    assert b"/Subtype /Image" not in out.read_bytes()


def test_unsupported_plain_svg_warns_before_rasterising(tmp_path):
    # Arrange
    pytest.importorskip("svglib")
    from figrecipe.diagram import Diagram

    icon = tmp_path / "grad.svg"
    icon.write_text(_GRADIENT)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("g", str(icon), 25, 15)
    # Act
    render = diagram.render
    # Assert
    with pytest.warns(UserWarning, match="cannot be drawn as vectors"):
        render()


def test_missing_icon_file_warns_instead_of_drawing_nothing_silently(tmp_path):
    # Arrange
    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("x", str(tmp_path / "absent.svg"), 25, 15)
    # Act
    render = diagram.render
    # Assert
    with pytest.warns(UserWarning, match="nothing drawn"):
        render()
