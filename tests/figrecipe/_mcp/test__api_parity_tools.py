"""A tool that does nothing says so instead of reporting success."""

import asyncio

import pytest

fastmcp = pytest.importorskip("fastmcp")

NOT_TOOLS = {
    "align_panels": {"figure_path": "a.png"},
    "align_smart": {"figure_path": "a.png"},
    "distribute_panels": {"figure_path": "a.png"},
    "save_bundle": {"figure_path": "a.png", "output_path": "a.zip"},
    "reproduce_bundle": {"path": "a.zip"},
}


def _server():
    from figrecipe._mcp._api_parity_tools import register_api_parity_tools

    server = fastmcp.FastMCP("figrecipe-parity-test")
    register_api_parity_tools(server)
    return server


async def _call(name, arguments):
    async with fastmcp.Client(_server()) as client:
        return await client.call_tool(name, arguments, raise_on_error=False)


@pytest.mark.parametrize("name", NOT_TOOLS)
def test_the_answer_is_an_error_that_names_the_python_call(name):
    # Arrange
    arguments = NOT_TOOLS[name]
    # Act
    answer = asyncio.run(_call(name, arguments))
    # Assert
    assert (answer.is_error, f"figrecipe.{name}(" in answer.content[0].text) == (
        True,
        True,
    )


def test_a_working_tool_still_answers():
    # Arrange
    name = "list_presets"
    # Act
    answer = asyncio.run(_call(name, {}))
    # Assert
    assert answer.is_error is False


# EOF
