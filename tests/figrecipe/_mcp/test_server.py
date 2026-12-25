"""figrecipe._mcp.server: its figure tools, called through a real MCP client.

SciTeX Hub run13 on dev (2026-12-22): ``plt_plot`` with
``output_path="figures/x.png"`` failed with ``[Errno 2] No such file or
directory`` in a project with no ``figures/`` yet. A figure tool asked to
save into a folder that does not exist creates it, like ``fr.save``.
"""

import pytest

SPEC = {"plots": [{"type": "line", "x": [0, 1, 2], "y": [1, 3, 2]}]}


def test_import__mcp_server_module():
    # Arrange
    module_path = "figrecipe._mcp.server"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_plt_plot_creates_the_output_folder(mcp_call, here):
    # Arrange
    arguments = {"spec": SPEC, "output_path": "figures/a.png"}
    # Act
    mcp_call("plt_plot", arguments)
    # Assert
    assert (here / "figures" / "a.png").is_file()


def test_plt_line_creates_the_output_folder(mcp_call, here):
    # Arrange
    arguments = {"x": [0, 1], "y": [1, 2], "output_path": "figures/b.png"}
    # Act
    mcp_call("plt_line", arguments)
    # Assert
    assert (here / "figures" / "b.png").is_file()


def test_plt_reproduce_creates_the_output_folder(mcp_call, here):
    # Arrange
    mcp_call("plt_plot", {"spec": SPEC, "output_path": "a.png"})
    # Act
    mcp_call("plt_reproduce", {"recipe_path": "a.yaml", "output_path": "again/a.png"})
    # Assert
    assert (here / "again" / "a.png").is_file()


def test_plt_compose_takes_positions_from_a_client(tmp_path):
    # Arrange
    import asyncio

    import figrecipe as fr
    from figrecipe._mcp.server import mcp

    fig, ax = fr.subplots(axes_width_mm=30, axes_height_mm=20)
    ax.plot([1, 2, 3], [1, 4, 9])
    fr.save(fig, tmp_path / "a.png", validate=False, verbose=False)
    place = {str(tmp_path / "a.yaml"): {"xy_mm": [0, 0], "size_mm": [50, 40]}}
    request = {"sources": place, "output_path": str(tmp_path / "out.png")}
    # Act
    result = asyncio.run(mcp.call_tool("plt_compose", request))
    # Assert
    panels = result.structured_content["layout_spec"]["panels"]
    assert [panel["size_mm"] for panel in panels.values()] == [[50, 40]]
