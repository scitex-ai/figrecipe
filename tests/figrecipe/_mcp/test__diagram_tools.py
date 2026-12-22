"""figrecipe._mcp._diagram_tools, called through a real MCP client.

A diagram tool asked to write into a folder that does not exist creates it,
like ``fr.save`` (SciTeX Hub run13 on dev, 2026-12-22: ``figures/`` did not
exist in the project and the save failed with ``[Errno 2]``).
"""

import shutil

import pytest

SPEC = {
    "nodes": [{"id": "a"}, {"id": "b"}],
    "edges": [{"source": "a", "target": "b"}],
}


def test_import__mcp__diagram_tools_module():
    # Arrange
    module_path = "figrecipe._mcp._diagram_tools"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.skipif(shutil.which("dot") is None, reason="graphviz (dot) not installed")
def test_diagram_render_creates_the_output_folder(mcp_call, here):
    # Arrange
    arguments = {
        "spec_dict": SPEC,
        "output_path": "figures/d.png",
        "backend": "graphviz",
    }
    # Act
    mcp_call("diagram_render", arguments)
    # Assert
    assert (here / "figures" / "d.png").is_file()


def test_diagram_compile_mermaid_creates_the_output_folder(mcp_call, here):
    # Arrange
    arguments = {"spec_dict": SPEC, "output_path": "figures/d.mmd"}
    # Act
    mcp_call("diagram_compile_mermaid", arguments)
    # Assert
    assert (here / "figures" / "d.mmd").is_file()


def test_diagram_compile_graphviz_creates_the_output_folder(mcp_call, here):
    # Arrange
    arguments = {"spec_dict": SPEC, "output_path": "figures/d.dot"}
    # Act
    mcp_call("diagram_compile_graphviz", arguments)
    # Assert
    assert (here / "figures" / "d.dot").is_file()
