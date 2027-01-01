"""Smoke import mirror for figrecipe._cli._diagram.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import json
import os
import shutil
import subprocess
import sys

import pytest
from click.testing import CliRunner

from figrecipe._cli._diagram import diagram
from figrecipe._diagram import GraphDiagram


def test_import__cli__diagram_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._diagram"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(
    "fmt,suffix,marker",
    [
        ("mermaid", ".mmd", "graph"),
        ("graphviz", ".dot", "digraph"),
        ("yaml", ".yaml", "type: pipeline"),
    ],
)
def test_create_writes_graph_compiler_output(tmp_path, fmt, suffix, marker):
    # Arrange
    target = tmp_path / ("pipeline" + suffix)
    # Act
    _invoke(
        [
            "create",
            str(target),
            "--type",
            "pipeline",
            "--title",
            "Pipeline",
            "--format",
            fmt,
        ],
    )
    # Assert
    assert marker in target.read_text()


def _invoke(args):
    result = CliRunner().invoke(diagram, args)
    if result.exception is not None:
        raise result.exception
    return result


def _graph_recipe(tmp_path):
    graph = GraphDiagram(type="pipeline", title="Owned graph", column="double")
    graph.add_node("input", "Input")
    graph.add_node("output", "Output")
    graph.add_edge("input", "output")
    path = tmp_path / "graph.yaml"
    graph.to_yaml(path)
    return path


def test_convert_yaml_preserves_graph_nodes_and_edges(tmp_path):
    # Arrange
    source = _graph_recipe(tmp_path)
    target = tmp_path / "converted.mmd"
    # Act
    _invoke(["convert", str(source), str(target)])
    # Assert
    loaded = GraphDiagram.from_mermaid(target)
    assert (
        {n.id for n in loaded.spec.nodes},
        [(e.source, e.target) for e in loaded.spec.edges],
    ) == ({"input", "output"}, [("input", "output")])


def test_convert_refuses_to_overwrite_source(tmp_path):
    # Arrange
    source = _graph_recipe(tmp_path)
    before = source.read_bytes()
    # Act
    result = CliRunner().invoke(
        diagram, ["convert", str(source), str(source), "--format", "mermaid"]
    )
    # Assert
    assert (
        result.exit_code,
        "Choose a different output path" in result.output,
        source.read_bytes(),
    ) == (2, True, before)


@pytest.mark.parametrize("link_method", ["symlink_to", "hardlink_to"])
@pytest.mark.parametrize(
    "command,suffix,options",
    [("convert", ".mmd", []), ("render", ".svg", ["--backend", "graphviz"])],
)
def test_diagram_rejects_aliased_output(
    tmp_path, link_method, command, suffix, options
):
    # Arrange
    source = _graph_recipe(tmp_path)
    before = source.read_bytes()
    target = source.with_suffix(suffix)
    getattr(target, link_method)(source)
    # Act
    result = CliRunner().invoke(diagram, [command, str(source), str(target), *options])
    # Assert
    assert (
        result.exit_code,
        "Choose a different output path" in result.output,
        source.read_bytes(),
        target.samefile(source),
    ) == (2, True, before, True)


def test_show_info_reads_graph_spec(tmp_path):
    # Arrange
    source = _graph_recipe(tmp_path)
    # Act
    result = _invoke(["show-info", str(source), "--json"])
    # Assert
    data = json.loads(result.output)
    assert data == {
        "path": str(source),
        "type": "pipeline",
        "title": "Owned graph",
        "nodes": 2,
        "edges": 1,
        "groups": 0,
        "column": "double",
    }


def test_split_loads_graph_and_reports_single_part(tmp_path):
    # Arrange
    source = _graph_recipe(tmp_path)
    # Act
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "diagram",
            "split",
            str(source),
            "--max-nodes",
            "12",
        ],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "SCITEX_LOGGING_LEVEL": "INFO"},
    )
    # Assert
    assert "doesn't need splitting" in result.stdout


@pytest.mark.parametrize("link_method", ["symlink_to", "hardlink_to"])
def test_split_rejects_source_alias_before_writing_any_part(tmp_path, link_method):
    # Arrange
    source = _graph_recipe(tmp_path)
    before = source.read_bytes()
    first_part = tmp_path / "graph_part1.mmd"
    second_part = tmp_path / "graph_part2.mmd"
    getattr(second_part, link_method)(source)
    # Act
    result = CliRunner().invoke(diagram, ["split", str(source), "--max-nodes", "1"])
    # Assert
    assert (
        result.exit_code,
        "Choose a different output" in result.output,
        source.read_bytes(),
        first_part.exists(),
        second_part.samefile(source),
    ) == (2, True, before, False, True)


def test_split_writes_both_parts_to_requested_directory(tmp_path):
    # Arrange
    source = _graph_recipe(tmp_path)
    output = tmp_path / "parts"
    # Act
    _invoke(["split", str(source), "--max-nodes", "1", "--output-dir", str(output)])
    # Assert
    assert sorted(path.name for path in output.glob("*.mmd")) == [
        "graph_part1.mmd",
        "graph_part2.mmd",
    ]


def test_render_graphviz_uses_real_backend_or_reports_missing_binary(tmp_path):
    # Arrange: no mock or online fallback; assert the exact local outcome.
    source = _graph_recipe(tmp_path)
    target = tmp_path / "graph.svg"
    has_dot = shutil.which("dot") is not None
    # Act
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "diagram",
            "render",
            str(source),
            str(target),
            "--backend",
            "graphviz",
        ],
        capture_output=True,
        text=True,
    )
    # Assert: absent binaries verify the error contract, not SVG acceptance.
    if has_dot:
        correct_output = target.is_file() and all(
            text in target.read_text() for text in ["<svg", "Input", "Output"]
        )
        expected_exit = 0
    else:
        correct_output = (
            not target.exists()
            and "graphviz (dot) not found" in result.stdout + result.stderr
        )
        expected_exit = 1
    assert (result.returncode, correct_output) == (expected_exit, True)


_JSON_POSITIONS = [(["--json"], []), ([], ["--json"]), (["--json"], ["--json"])]


@pytest.mark.parametrize("root_flags,local_flags", _JSON_POSITIONS)
def test_diagram_info_honors_json_position(tmp_path, root_flags, local_flags):
    # Arrange
    from figrecipe._cli import main

    path = _graph_recipe(tmp_path)
    args = [*root_flags, "diagram", "show-info", str(path), *local_flags]
    expected = {
        "path": str(path),
        "type": "pipeline",
        "title": "Owned graph",
        "nodes": 2,
        "edges": 1,
        "groups": 0,
        "column": "double",
    }
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, json.loads(result.stdout)) == (0, expected)


@pytest.mark.parametrize("root_flags,local_flags", _JSON_POSITIONS)
def test_diagram_presets_honor_json_position(root_flags, local_flags):
    # Arrange
    from figrecipe._cli import main
    from figrecipe._diagram import list_presets

    args = [*root_flags, "diagram", "show-presets", *local_flags]
    expected = list_presets()
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, json.loads(result.stdout)) == (0, expected)


@pytest.mark.parametrize("root_flags,local_flags", _JSON_POSITIONS)
def test_diagram_backends_honor_json_position(root_flags, local_flags):
    # Arrange
    from figrecipe._cli import main
    from figrecipe._diagram._shared._render import get_available_backends

    args = [*root_flags, "diagram", "show-backends", *local_flags]
    expected = get_available_backends()
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, json.loads(result.stdout)) == (0, expected)


def test_diagram_info_preserves_default_text(tmp_path):
    # Arrange
    args = [
        sys.executable,
        "-m",
        "figrecipe",
        "diagram",
        "show-info",
        str(_graph_recipe(tmp_path)),
    ]
    # Act
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        env={**os.environ, "SCITEX_LOGGING_LEVEL": "INFO"},
    )
    # Assert
    assert (result.returncode, "Diagram Info:" in result.stdout) == (0, True)


@pytest.mark.parametrize(
    "command,heading",
    [
        ("show-presets", "Available Diagram Presets:"),
        ("show-backends", "Diagram Rendering Backends:"),
    ],
)
def test_diagram_catalogs_preserve_default_text(command, heading):
    # Arrange
    args = [sys.executable, "-m", "figrecipe", "diagram", command]
    # Act
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        env={**os.environ, "SCITEX_LOGGING_LEVEL": "INFO"},
    )
    # Assert
    assert (result.returncode, heading in result.stdout) == (0, True)


@pytest.mark.parametrize("root_flags", [[], ["--json"]])
def test_diagram_info_missing_file_remains_usage_error(tmp_path, root_flags):
    # Arrange
    from figrecipe._cli import main

    path = tmp_path / "missing.yaml"
    args = [*root_flags, "diagram", "show-info", str(path)]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, "does not exist" in result.stderr) == (2, True)
