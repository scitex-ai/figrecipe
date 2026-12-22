"""Fixtures for calling figrecipe's MCP tools through a real FastMCP client."""

import asyncio
import os

import pytest


@pytest.fixture
def mcp_call():
    """``mcp_call(name, arguments)``: one tool call on figrecipe's MCP server."""
    fastmcp = pytest.importorskip("fastmcp")
    from figrecipe._mcp.server import mcp

    def call(name: str, arguments: dict):
        async def run():
            async with fastmcp.Client(mcp) as client:
                return await client.call_tool_mcp(name, arguments)

        return asyncio.run(run())

    return call


@pytest.fixture
def here(tmp_path):
    """A fresh working directory, like a project with no ``figures/`` yet."""
    before = os.getcwd()
    os.chdir(tmp_path)
    yield tmp_path
    os.chdir(before)

