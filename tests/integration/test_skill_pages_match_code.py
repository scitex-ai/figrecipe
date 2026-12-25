"""The skill pages name commands, options and MCP tools that exist."""

import asyncio
import re
import shlex
from pathlib import Path

import click
import pytest

import figrecipe
from figrecipe._cli import main

PAGES = sorted((Path(figrecipe.__file__).parent / "_skills/figrecipe").glob("*.md"))
TOOL = re.compile(r"`((?:plt|fr|diagram)_[a-z0-9_]+)`")
#: Pages whose tables list MCP tools.
TOOL_PAGES = [p for p in PAGES if p.name[:2] in ("07", "14", "16")]


def _commands(page):
    """The ``figrecipe ...`` lines of a page's bash blocks, without comments."""
    for block in re.findall(r"```bash\n(.*?)```", page.read_text("utf-8"), re.S):
        for line in block.splitlines():
            if line.startswith("figrecipe "):
                yield shlex.split(line, comments=True)[1:]


def _unknown(words):
    """The first word of a command line that figrecipe does not know, or None."""
    command = main
    for word in words:
        if word.startswith("-"):
            names = {o for p in command.params for o in p.opts + p.secondary_opts}
            if word not in names | {"-h", "--help"}:
                return word
        elif isinstance(command, click.Group):
            found = command.get_command(click.Context(command), word)
            if found is None:
                return word
            command = found
    return None


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_commands_on_the_page_exist(page):
    # Arrange
    commands = list(_commands(page))
    # Act
    wrong = [(" ".join(c), _unknown(c)) for c in commands if _unknown(c)]
    # Assert
    assert wrong == []


@pytest.mark.parametrize("page", TOOL_PAGES, ids=lambda p: p.name)
def test_tools_on_the_page_exist(page):
    # Arrange
    pytest.importorskip("fastmcp")
    from figrecipe._mcp.server import mcp

    tools = {tool.name for tool in asyncio.run(mcp.list_tools())}
    # Act
    wrong = sorted(set(TOOL.findall(page.read_text("utf-8"))) - tools)
    # Assert
    assert wrong == []


def test_an_unknown_command_is_noticed():
    # Arrange
    words = ["hitmap", "recipe.yaml"]
    # Act
    unknown = _unknown(words)
    # Assert
    assert unknown == "hitmap"
