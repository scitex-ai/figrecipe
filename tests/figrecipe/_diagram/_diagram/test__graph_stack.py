"""Stacking sibling graph nodes, and SVG text: one property per test.

The rule is general (no file type or directory is special), so the cases are
data inputs, output figures and intermediate files.
"""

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


def _file(node_id, path, kind):
    parent = path.rsplit("/", 1)[0] + "/"
    return {
        "id": node_id,
        "title": path,
        "subtitle": f"{kind.title()} · {node_id}",
        "shape": "file",
        "stack": parent,
        "kind": kind,
    }


def _run(node_id):
    return {"id": node_id, "title": f"{node_id}.py", "state": "run"}


def _pipeline(n_raw=3, n_fig=3, n_mid=3):
    """raw/*.csv -> clean -> mid/*.parquet -> plot -> figures/*.png (+ table)."""
    nodes = [_file(f"r{i}", f"data/raw/s{i}.csv", "input") for i in range(n_raw)]
    nodes += [_run("clean"), _run("plot")]
    nodes += [_file(f"m{i}", f"work/mid/p{i}.parquet", "output") for i in range(n_mid)]
    nodes += [_file(f"g{i}", f"figures/fig{i}.png", "output") for i in range(n_fig)]
    nodes.append(_file("t", "tables/summary.csv", "output"))
    edges = [{"source": f"r{i}", "target": "clean"} for i in range(n_raw)]
    edges += [{"source": "clean", "target": f"m{i}"} for i in range(n_mid)]
    edges += [{"source": f"m{i}", "target": "plot"} for i in range(n_mid)]
    edges += [{"source": "plot", "target": f"g{i}"} for i in range(n_fig)]
    edges.append({"source": "plot", "target": "t"})
    return nodes, edges


def _stacked(nodes, stack_id):
    return next(n for n in nodes if n["id"] == stack_id)


def test_data_inputs_with_the_same_consumer_stack():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:r0"] == ["r0", "r1", "r2"]


def test_output_figures_with_the_same_producer_stack():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:g0"] == ["g0", "g1", "g2"]


def test_intermediate_files_between_two_runs_stack():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:m0"] == ["m0", "m1", "m2"]


def test_stack_title_is_the_shared_pattern_and_count():
    # Arrange
    nodes, edges = _pipeline(n_raw=12)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:r0")["title"] == "data/raw/*.csv (12)"


def test_mixed_suffixes_give_a_bare_directory_pattern():
    # Arrange
    nodes, edges = _pipeline()
    nodes[1]["title"] = "data/raw/s1.tsv"
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:r0")["title"] == "data/raw/* (3)"


def test_a_stack_lists_a_few_members_then_a_count():
    # Arrange
    nodes, edges = _pipeline(n_raw=9)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:r0")["lines"] == [
        "s0.csv",
        "s1.csv",
        "s2.csv",
        "s3.csv",
        "+5 more",
    ]


def test_stacked_subtitle_keeps_only_the_shared_lead():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:g0")["subtitle"] == "Output"


def test_edges_of_a_stack_are_drawn_once():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    _nodes, out_edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert sorted((e["source"], e["target"]) for e in out_edges) == [
        ("clean", "stack:m0"),
        ("plot", "stack:g0"),
        ("plot", "t"),
        ("stack:m0", "plot"),
        ("stack:r0", "clean"),
    ]


def test_siblings_with_different_consumers_never_stack():
    # Arrange: s2.csv also feeds the plotting run directly.
    nodes, edges = _pipeline()
    edges.append({"source": "r2", "target": "plot"})
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:r0"] == ["r0", "r1"]


def test_siblings_with_different_producers_never_stack():
    # Arrange: fig2.png comes from the cleaning run, not the plotting run.
    nodes, edges = _pipeline()
    edges = [e for e in edges if e["target"] != "g2"]
    edges.append({"source": "clean", "target": "g2"})
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:g0"] == ["g0", "g1"]


def _per_run_inputs(n=5, name="result.json", consumer="summarise"):
    """``n`` files of one name, each in its own run directory, feed one run."""
    nodes = [_file(f"x{i}", f"runs/r{i}/{name}", "input") for i in range(n)]
    nodes.append(_run(consumer))
    edges = [{"source": f"x{i}", "target": consumer} for i in range(n)]
    return nodes, edges


def test_one_file_name_across_run_directories_stacks():
    # Arrange
    nodes, edges = _per_run_inputs(5)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:x0")["title"] == "runs/**/result.json (5)"


def test_one_suffix_across_directories_stacks():
    # Arrange
    nodes = [_file(f"s{i}", f"src/m{i}/mod{i}.py", "input") for i in range(3)]
    nodes.append(_run("p"))
    edges = [{"source": f"s{i}", "target": "p"} for i in range(3)]
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:s0")["title"] == "src/**/*.py (3)"


def test_a_name_group_lists_paths_below_the_common_prefix():
    # Arrange
    nodes, edges = _per_run_inputs(3)
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert _stacked(out_nodes, "stack:x0")["lines"] == [
        "r0/result.json",
        "r1/result.json",
        "r2/result.json",
    ]


def test_one_name_with_different_consumers_never_stacks():
    # Arrange: every result.json feeds its own run.
    nodes = [_file(f"x{i}", f"runs/r{i}/result.json", "input") for i in range(3)]
    nodes += [_run(f"p{i}") for i in range(3)]
    edges = [{"source": f"x{i}", "target": f"p{i}"} for i in range(3)]
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks == {}


def test_a_directory_stack_takes_precedence_over_a_name_stack():
    # Arrange: two result.json share runs/r0/, three more sit one per run dir.
    nodes, edges = _per_run_inputs(3)
    nodes += [_file("y0", "runs/r0/a/result.json", "input")]
    nodes[-1]["stack"] = "runs/r0/"
    nodes[0]["title"] = "runs/r0/result.json"
    edges.append({"source": "y0", "target": "summarise"})
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert (stacks["stack:x0"], stacks["stack:x1"]) == (["x0", "y0"], ["x1", "x2"])


def test_siblings_of_a_different_kind_never_stack():
    # Arrange
    nodes, edges = _pipeline()
    nodes[2]["kind"] = "reference"
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:r0"] == ["r0", "r1"]


def test_a_failing_sibling_stays_on_its_own():
    # Arrange
    nodes, edges = _pipeline()
    nodes[2]["state"] = "failing"
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks["stack:r0"] == ["r0", "r1"]


def test_a_lone_file_in_its_directory_is_not_stacked():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    out_nodes, _edges, _stacks = stack_nodes(nodes, edges)
    # Assert
    assert "t" in {n["id"] for n in out_nodes}


def test_nodes_without_a_stack_label_are_left_alone():
    # Arrange
    nodes, edges = _pipeline()
    for node in nodes:
        node.pop("stack", None)
    # Act
    _nodes, _edges, stacks = stack_nodes(nodes, edges)
    # Assert
    assert stacks == {}


def test_stack_min_below_two_disables_stacking():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    drawn = render_graph(nodes, edges, layout="layered", stack_min=0)
    # Assert
    assert (drawn.stacks, len(drawn.boxes)) == ({}, len(nodes))


def test_render_graph_reports_its_stacks():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    drawn = render_graph(nodes, edges, layout="layered")
    # Assert
    assert sorted(drawn.boxes) == [
        "clean",
        "plot",
        "stack:g0",
        "stack:m0",
        "stack:r0",
        "t",
    ]


@needs_dot
def test_dot_gives_a_stacked_box_its_own_height():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    drawn = render_graph(nodes, edges, layout="dot")
    # Assert
    assert drawn.boxes["stack:r0"][3] > drawn.boxes["t"][3]


def test_text_mode_writes_svg_text_elements():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    drawn = render_graph(nodes, edges, layout="layered", text_as="text")
    # Assert
    assert ("<text" in drawn.svg, "data/raw/*.csv" in drawn.svg) == (True, True)


def test_text_mode_is_smaller_than_glyph_outlines():
    # Arrange
    nodes, edges = _pipeline()
    # Act
    as_text = render_graph(nodes, edges, layout="layered", text_as="text")
    as_path = render_graph(nodes, edges, layout="layered", text_as="path")
    # Assert
    assert len(as_text.svg) < len(as_path.svg) / 2


def test_unknown_text_mode_is_refused():
    # Arrange
    nodes, edges = _pipeline()

    # Act
    def draw():
        render_graph(nodes, edges, layout="layered", text_as="glyphs")

    # Assert
    with pytest.raises(ValueError, match="text_as"):
        draw()
