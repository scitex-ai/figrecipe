"""Actual local MCP catalog discovery through root and local JSON options."""

import json

import pytest
from click.testing import CliRunner

from figrecipe._cli import main
from figrecipe._cli._mcp import _get_tools_dict
from figrecipe._mcp.server import mcp


@pytest.mark.parametrize(("filters", "prefix"), [
    ([], ""), (["--module", "plt"], "plt_"),
    (["--module", "diagram"], "diagram_"),
])
@pytest.mark.parametrize("position", ["root", "local", "both"])
def test_mcp_json_names_match_native_registry(filters, prefix, position):
    # Arrange
    expected = {name for name in _get_tools_dict(mcp) if name.startswith(prefix)}
    args = ["mcp", "list-tools", *filters]
    variants = {"root": ["--json", *args], "local": [*args, "--json"],
                "both": ["--json", *args, "--json"]}
    # Act
    result = CliRunner().invoke(main, variants[position])
    data = json.loads(result.stdout)
    actual = {tool["name"] for module in data["modules"].values() for tool in module["tools"]}
    # Assert
    assert (result.exit_code, data["total"], actual) == (0, len(expected), expected)


def test_mcp_text_remains_available():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["mcp", "list-tools", "--module", "plt"])
    # Assert
    assert (result.exit_code, "FigRecipe MCP:" in result.stdout) == (0, True)


def test_mcp_unknown_module_fails():
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, ["--json", "mcp", "list-tools", "--module", "missing7f8a"])
    # Assert
    assert (result.exit_code, "Unknown module" in result.stderr) == (1, True)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_plot_tool_creates_an_image_and_recipe(tmp_path, source):
    # Arrange
    import html
    import re
    import subprocess
    import sys
    from pathlib import Path
    from textwrap import dedent

    root = Path(__file__).resolve().parents[3]
    if source == "sphinx":
        page = (root / "docs/sphinx/mcp_spec.rst").read_text(encoding="utf-8")
        section = page.split("\nplt_plot\n", 1)[1].split("\nplt_reproduce\n", 1)[0]
        code = dedent(section.split(".. code-block:: python\n\n", 1)[1])
    else:
        page = (root / "src/figrecipe/_sphinx_html/mcp_spec.html").read_text(
            encoding="utf-8"
        )
        section = page.split('<section id="plt-plot">', 1)[1].split("</section>", 1)[0]
        block = section.split("<pre>", 1)[1].split("</pre>", 1)[0]
        code = html.unescape(re.sub(r"</?span(?: [^>]*)?>", "", block))

    # Act
    script = tmp_path / "example.py"
    script.write_text(code, encoding="utf-8")
    subprocess.run([sys.executable, str(script)], cwd=tmp_path, check=True, timeout=30)

    # Assert
    assert (
        (tmp_path / "fig.png").read_bytes()[:8],
        (tmp_path / "fig.yaml").stat().st_size > 0,
    ) == (b"\x89PNG\r\n\x1a\n", True)
