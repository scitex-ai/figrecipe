"""Diagram.to_svg: in-memory SVG with box rectangles, cropped without a raster pass.

One observable property per test (STX-TQ002 / STX-TQ007).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")

from figrecipe.diagram import Diagram  # noqa: E402

_VIEWBOX = re.compile(r'viewBox="0 0 ([\d.]+) ([\d.]+)"')


def _chain(n: int = 3) -> Diagram:
    diagram = Diagram(width_mm=170, height_mm=60)
    ids = [f"n{i}" for i in range(n)]
    for node_id in ids:
        diagram.add_box(node_id, node_id.upper())
    for source, target in zip(ids, ids[1:]):
        diagram.add_arrow(source, target)
    diagram.auto_layout(layout="lr")
    return diagram


def test_to_svg_returns_parseable_svg_document():
    # Arrange
    diagram = _chain()
    # Act
    result = diagram.to_svg(validate=False)
    # Assert
    assert ET.fromstring(result.svg).tag.endswith("svg")


def test_to_svg_reports_the_viewbox_size():
    # Arrange
    diagram = _chain()
    # Act
    result = diagram.to_svg(validate=False)
    width, height = map(float, _VIEWBOX.search(result.svg).groups())
    # Assert
    assert (round(width), round(height)) == (round(result.width), round(result.height))


def test_to_svg_has_a_rectangle_for_every_box():
    # Arrange
    diagram = _chain(4)
    # Act
    result = diagram.to_svg(validate=False)
    # Assert
    assert sorted(result.boxes) == ["n0", "n1", "n2", "n3"]


def test_to_svg_boxes_lie_inside_the_viewport():
    # Arrange
    diagram = _chain(4)
    # Act
    result = diagram.to_svg(validate=False)
    # Assert
    assert all(
        x >= 0 and y >= 0 and x + w <= result.width and y + h <= result.height
        for x, y, w, h in result.boxes.values()
    )


def test_to_svg_crops_away_the_empty_canvas():
    # Arrange: one row of boxes on a canvas far taller than the row.
    diagram = _chain(4)
    # Act
    result = diagram.to_svg(validate=False)
    tallest = max(h for _, _, _, h in result.boxes.values())
    # Assert
    assert result.height < 2 * tallest


def test_to_svg_places_a_left_to_right_chain_left_to_right():
    # Arrange
    diagram = _chain(3)
    # Act
    boxes = diagram.to_svg(validate=False).boxes
    # Assert
    assert boxes["n0"][0] < boxes["n1"][0] < boxes["n2"][0]


def test_to_svg_is_byte_stable_for_the_same_diagram():
    # Arrange
    first, second = _chain(), _chain()
    # Act
    texts = {first.to_svg(validate=False).svg, second.to_svg(validate=False).svg}
    # Assert
    assert len(texts) == 1


def test_render_with_validate_false_skips_the_layout_rules():
    # Arrange: two boxes stacked on the same spot violate the overlap rule.
    diagram = Diagram(width_mm=80, height_mm=60)
    diagram.add_box("a", "A", x_mm=40, y_mm=30, width_mm=30, height_mm=15)
    diagram.add_box("b", "B", x_mm=40, y_mm=30, width_mm=30, height_mm=15)
    # Act
    fig, _ = diagram.render(validate=False)
    # Assert
    assert fig._figrecipe_validation_errors == []


def test_to_svg_draws_one_diagram_mm_as_one_physical_mm():
    # Arrange: a 40 mm box; default subplot margins drew it ~0.78 as wide.
    diagram = Diagram(width_mm=100, height_mm=40)
    diagram.add_box("a", "A", x_mm=50, y_mm=20, width_mm=40, height_mm=20)
    # Act
    width_pt = diagram.to_svg(validate=False).boxes["a"][2]
    # Assert
    assert abs(width_pt - 40 * 72 / 25.4) < 1.0


def test_to_svg_never_paints_the_canvas():
    """The SVG needs positions and text sizes, not a picture (issue 599)."""
    # Arrange
    import sys

    diagram = _chain()
    painted = []

    def watch(frame, event, _arg):
        code = frame.f_code
        if event == "call" and code.co_name in ("draw_path", "draw_text"):
            if code.co_filename.endswith("backend_agg.py"):
                painted.append(code.co_name)

    # Act
    sys.setprofile(watch)
    try:
        diagram.to_svg()
    finally:
        sys.setprofile(None)
    # Assert
    assert painted == []
