"""Stacking sibling graph nodes, and SVG text: one property per test."""

from __future__ import annotations

import shutil

import matplotlib
import pytest

matplotlib.use("Agg")

from figrecipe._diagram._diagram._graph_stack import stack_nodes  # noqa: E402
from figrecipe.diagram import render_graph  # noqa: E402

needs_dot = pytest.mark.skipif(
    shutil.which("dot") is None, reason="Graphviz dot not installed"
)


def _config_graph(n_config=3):
    """``n_config`` config files and one data file feed one run -> output."""
    nodes = [
        {
            "id": f"c{i}",
            "title": f"config/C{i}.yaml",
            "subtitle": f"Input · {i:06d}",
            "shape": "file",
            "stack": "config/",
        }
        for i in range(n_config)
    ]
    nodes += [
        {
            "id": "d",
            "title": "data/raw.csv",
            "subtitle": "Input",
            "shape": "file",
            "stack": "data/",
        },
        {"id": "p", "title": "run.py", "subtitle": "Processing", "state": "run"},
        {"id": "o", "title": "out.csv", "subtitle": "Output", "shape": "file"},
    ]
    edges = [{"source": f"c{i}", "target": "p"} for i in range(n_config)]
    edges += [{"source": "d", "target": "p"}, {"source": "p", "target": "o"}]
    return nodes, edges


def test_siblings_with_the_same_edges_become_one_node():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    out_nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert (sorted(n["id"] for n in out_nodes), stacks) == (
        ["d", "o", "p", "stack:c0"],
        {"stack:c0": ["c0", "c1", "c2"]},
    )


def test_stacked_node_names_its_directory_count_and_members():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    stacked = next(n for n in out_nodes if n["id"] == "stack:c0")
    # Assert
    assert (stacked["title"], stacked["subtitle"], stacked["lines"]) == (
        "config/ (3 .yaml)",
        "Input",
        ["C0.yaml", "C1.yaml", "C2.yaml"],
    )


def test_a_long_stack_lists_a_few_members_then_a_count():
    # Arrange
    nodes, edges = _config_graph(9)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    stacked = next(n for n in out_nodes if n["id"] == "stack:c0")
    # Assert
    assert stacked["lines"][-1] == "+5 more"


def test_edges_of_a_stack_are_drawn_once():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    _nodes, out_edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert sorted((e["source"], e["target"]) for e in out_edges) == [
        ("d", "p"),
        ("p", "o"),
        ("stack:c0", "p"),
    ]


def test_nodes_connected_differently_never_stack():
    # Arrange: c2 also feeds the output directly.
    nodes, edges = _config_graph(3)
    edges.append({"source": "c2", "target": "o"})
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks == {"stack:c0": ["c0", "c1"]}


def test_nodes_in_a_different_state_never_stack():
    # Arrange: a failing file must stay visible on its own.
    nodes, edges = _config_graph(3)
    nodes[2]["state"] = "failing"
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks == {"stack:c0": ["c0", "c1"]}


def test_nodes_without_a_stack_label_are_left_alone():
    # Arrange
    nodes, edges = _config_graph(3)
    for node in nodes:
        node.pop("stack", None)
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks == {}


def test_stack_min_below_two_disables_stacking():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    drawn = render_graph(nodes, edges, layout="layered", stack_min=0)
    # Assert
    assert (drawn.stacks, len(drawn.boxes)) == ({}, 6)


def test_render_graph_reports_its_stacks():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    drawn = render_graph(nodes, edges, layout="layered")
    # Assert
    assert (drawn.stacks, sorted(drawn.boxes)) == (
        {"stack:c0": ["c0", "c1", "c2"]},
        ["d", "o", "p", "stack:c0"],
    )


@needs_dot
def test_dot_gives_a_stacked_box_its_own_height():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    drawn = render_graph(nodes, edges, layout="dot")
    # Assert
    assert drawn.boxes["stack:c0"][3] > drawn.boxes["d"][3]


def test_text_mode_writes_svg_text_elements():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    drawn = render_graph(nodes, edges, layout="layered", text_as="text")
    # Assert
    assert ("<text" in drawn.svg, "config/" in drawn.svg) == (True, True)


def test_text_mode_is_smaller_than_glyph_outlines():
    # Arrange
    nodes, edges = _config_graph(3)
    # Act
    as_text = render_graph(nodes, edges, layout="layered", text_as="text")
    as_path = render_graph(nodes, edges, layout="layered", text_as="path")
    # Assert
    assert len(as_text.svg) < len(as_path.svg) / 2


def test_unknown_text_mode_is_refused():
    # Arrange
    nodes, edges = _config_graph(1)

    # Act
    def draw():
        render_graph(nodes, edges, layout="layered", text_as="glyphs")

    # Assert
    with pytest.raises(ValueError, match="text_as"):
        draw()
