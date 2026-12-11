"""render_graph: graph data to web SVG with a box per node (one property per test)."""

from __future__ import annotations

import shutil
import xml.etree.ElementTree as ET

import matplotlib
import pytest

matplotlib.use("Agg")

from figrecipe.diagram import GRAPH_STATES, render_graph  # noqa: E402

NODES = [
    {
        "id": "in",
        "title": "data/raw.csv",
        "subtitle": "Input · a1b2c3",
        "shape": "file",
    },
    {
        "id": "run",
        "title": "scripts/fit.py",
        "subtitle": "Processing",
        "shape": "box",
        "state": "run",
    },
    {
        "id": "out",
        "title": "results/$x$.json",
        "subtitle": "Output",
        "shape": "file",
        "state": "failing",
        "lines": ["FAILED: CHANGED"],
    },
    {
        "id": "c",
        "title": "auc",
        "subtitle": "Claim",
        "shape": "stadium",
        "state": "supported",
    },
]
EDGES = [
    {"source": "in", "target": "run"},
    {"source": "run", "target": "out"},
    {"source": "out", "target": "c", "label": "supports"},
]
needs_dot = pytest.mark.skipif(
    shutil.which("dot") is None, reason="Graphviz dot not installed"
)


def test_layered_render_is_parseable_svg():
    # Arrange
    nodes, edges = NODES, EDGES
    # Act
    drawn = render_graph(nodes, edges, layout="layered")
    # Assert
    assert ET.fromstring(drawn.svg).tag.endswith("svg")


def test_every_node_gets_a_box():
    # Arrange
    nodes, edges = NODES, EDGES
    # Act
    drawn = render_graph(nodes, edges, layout="layered")
    # Assert
    assert sorted(drawn.boxes) == ["c", "in", "out", "run"]


def test_a_chain_reads_left_to_right():
    # Arrange
    nodes, edges = NODES, EDGES
    # Act
    boxes = render_graph(nodes, edges, layout="layered").boxes
    # Assert
    assert boxes["in"][0] < boxes["run"][0] < boxes["out"][0] < boxes["c"][0]


def test_a_tall_fan_in_is_not_stretched_wide():
    # Arrange: 30 inputs into one run; a fixed canvas spread the columns apart.
    nodes = [{"id": f"i{i}", "title": f"in_{i}.csv"} for i in range(30)]
    nodes += [{"id": "run", "title": "run.py"}]
    edges = [{"source": f"i{i}", "target": "run"} for i in range(30)]
    # Act
    drawn = render_graph(nodes, edges, layout="layered")
    # Assert
    assert drawn.width < drawn.height


def test_unknown_layout_is_refused():
    # Arrange
    layout = "spiral"
    # Act
    call = lambda: render_graph(NODES, EDGES, layout=layout)
    # Assert
    with pytest.raises(ValueError):
        call()


def test_state_palette_names_the_provenance_states():
    # Arrange
    expected = {"supported", "not_supported", "not_checkable", "failing", "run", "file"}
    # Act
    names = set(GRAPH_STATES)
    # Assert
    assert expected <= names


@needs_dot
def test_dot_layout_boxes_every_node_left_to_right():
    # Arrange
    nodes, edges = NODES, EDGES
    # Act
    boxes = render_graph(nodes, edges, layout="dot").boxes
    # Assert
    assert boxes["in"][0] < boxes["run"][0] < boxes["out"][0] < boxes["c"][0]


def test_a_long_path_title_is_cut_to_fit_its_box():
    # Arrange: a title wider than the widest box (it overflowed in 0.47.0).
    from figrecipe._diagram._diagram._graph_svg import (
        _PAD_MM,
        _fit_labels,
        _text_mm,
    )
    from figrecipe._diagram._shared._styles_native import resolve_font_config

    long_title = "scripts/mnist/01_fetch_mnist_out/data/mnist/dataset_record.json"
    font = resolve_font_config()
    # Act
    fitted, (width, _h) = _fit_labels([{"id": "o", "title": long_title}])
    title = fitted["o"][0]
    used = _text_mm(title, font["node_size"], "bold", font["family_chain"])
    # Assert
    assert title.startswith("…") and used <= width - 2 * _PAD_MM


def test_a_cut_label_keeps_the_longest_tail_that_fits():
    # Arrange: a long input path, as in a pruned graph of many archived runs.
    from figrecipe._diagram._diagram._graph_svg import _fit, _text_mm

    path = (
        "/scratch/user/runs/e5/overhead/synth_n100_k1_small/units/noaudit-3/result.json"
    )
    args = (7, "normal", ["sans-serif"])
    max_mm = 40.0
    # Act
    fitted = _fit(path, *args, max_mm)
    longer = "…" + path[len(path) - len(fitted) :]
    # Assert: it fits, and one more leading character would not.
    assert (
        fitted.startswith("…"),
        _text_mm(fitted, *args) <= max_mm,
        _text_mm(longer, *args) > max_mm,
    ) == (True, True, True)


def test_cutting_a_label_measures_logarithmically_many_widths():
    # Arrange: count the distinct font measurements one long label costs
    # (the measurement cache records each one as a miss).
    from figrecipe._diagram._diagram._graph_svg import _fit, _measured_mm

    path = "/a/very/long/archived/run/directory/" * 6 + "result.json"
    _measured_mm.cache_clear()
    # Act
    _fit(path, 7, "normal", ["sans-serif"], 30.0)
    # Assert: a bisection, not one measurement per dropped character.
    assert _measured_mm.cache_info().misses <= len(path).bit_length() + 2


def test_fan_in_edges_meet_their_target_at_distinct_points():
    # Arrange
    from figrecipe._diagram._diagram._graph_svg import _spread_ports
    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=120, height_mm=120)
    for i, y in enumerate((100, 60, 20)):
        diagram.add_box(f"i{i}", f"I{i}", x_mm=20, y_mm=y, width_mm=30, height_mm=12)
        diagram.add_arrow(f"i{i}", "run", source_anchor="right", target_anchor="left")
    diagram.add_box("run", "R", x_mm=90, y_mm=60, width_mm=30, height_mm=12)
    # Act
    _spread_ports(diagram)
    offsets = [a.target_dy for a in diagram._arrows]
    # Assert: top input enters highest, bottom input lowest.
    assert offsets == sorted(offsets, reverse=True) and len(set(offsets)) == 3
