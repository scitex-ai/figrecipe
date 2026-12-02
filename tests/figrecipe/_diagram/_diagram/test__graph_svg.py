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
