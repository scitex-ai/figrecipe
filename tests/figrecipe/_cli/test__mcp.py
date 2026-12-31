"""Actual local MCP catalog discovery through root and local JSON options."""

import json

import pytest
from click.testing import CliRunner

from figrecipe._cli import main
from figrecipe._cli._mcp import _get_tools_dict
from figrecipe._mcp.server import mcp


@pytest.mark.parametrize(
    ("filters", "prefix"),
    [
        ([], ""),
        (["--module", "plt"], "plt_"),
        (["--module", "diagram"], "diagram_"),
    ],
)
@pytest.mark.parametrize("position", ["root", "local", "both"])
def test_mcp_json_names_match_native_registry(filters, prefix, position):
    # Arrange
    expected = {name for name in _get_tools_dict(mcp) if name.startswith(prefix)}
    args = ["mcp", "list-tools", *filters]
    variants = {
        "root": ["--json", *args],
        "local": [*args, "--json"],
        "both": ["--json", *args, "--json"],
    }
    # Act
    result = CliRunner().invoke(main, variants[position])
    data = json.loads(result.stdout)
    actual = {
        tool["name"] for module in data["modules"].values() for tool in module["tools"]
    }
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
    result = runner.invoke(
        main, ["--json", "mcp", "list-tools", "--module", "missing7f8a"]
    )
    # Assert
    assert (result.exit_code, "Unknown module" in result.stderr) == (1, True)


def _read_documented_tool_block(source, tool, language="python"):
    import html
    import re
    from pathlib import Path
    from textwrap import dedent

    root = Path(__file__).resolve().parents[3]
    if source == "sphinx":
        page = (root / "docs/sphinx/mcp_spec.rst").read_text(encoding="utf-8")
        section = page.split(f"\n{tool}\n", 1)[1]
        block = section.split(f".. code-block:: {language}\n\n", 1)[1]
        return dedent(re.split(r"^[^\s]", block, maxsplit=1, flags=re.MULTILINE)[0])

    page = (root / "src/figrecipe/_sphinx_html/mcp_spec.html").read_text(
        encoding="utf-8"
    )
    anchor = tool.replace("_", "-")
    section = page.split(f'<section id="{anchor}">', 1)[1].split("</section>", 1)[0]
    marker = f"highlight-{language} notranslate"
    highlighted = section.split(marker, 1)[1]
    block = highlighted.split("<pre>", 1)[1].split("</pre>", 1)[0]
    return html.unescape(re.sub(r"</?span(?: [^>]*)?>", "", block))


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_plot_reproduce_and_compose_workflow(tmp_path, source):
    # Arrange
    import subprocess
    import sys

    from PIL import Image, ImageChops

    scripts = []
    for tool in ("plt_plot", "plt_reproduce", "plt_compose"):
        script = tmp_path / f"{tool}.py"
        script.write_text(_read_documented_tool_block(source, tool), encoding="utf-8")
        scripts.append(script)

    # Act
    for script in scripts:
        subprocess.run(
            [sys.executable, str(script)], cwd=tmp_path, check=True, timeout=30
        )
    with (
        Image.open(tmp_path / "fig.png") as original,
        Image.open(tmp_path / "reproduced.png") as reproduced,
    ):
        same_size = original.size == reproduced.size
        same_pixels = (
            original.convert("RGBA").tobytes() == reproduced.convert("RGBA").tobytes()
        )
        panel_width = original.width
    with Image.open(tmp_path / "combined.png") as combined:
        blue_marks = ImageChops.subtract(
            combined.getchannel("B"), combined.getchannel("R")
        )
        middle = combined.width // 2
        left_marks = blue_marks.crop((0, 0, middle, combined.height)).getbbox()
        right_marks = blue_marks.crop(
            (middle, 0, combined.width, combined.height)
        ).getbbox()
        has_two_panels = combined.width > 2 * panel_width and bool(
            left_marks and right_marks
        )

    # Assert
    assert (same_size, same_pixels, has_two_panels) == (True, True, True)


def _run_documented_json_tool(tmp_path, source, tool):
    import subprocess
    import sys

    script = tmp_path / f"{tool}.py"
    script.write_text(_read_documented_tool_block(source, tool), encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        stdout=subprocess.PIPE,
        text=True,
        check=True,
        timeout=30,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
@pytest.mark.parametrize(
    ("tool", "expected"),
    [
        ("plt_info", {"n_axes": 1}),
        ("plt_extract_data", {"curve": {"x": [0, 1, 2], "y": [0, 1, 4]}}),
        ("plt_validate", {"valid": True, "mse": 0.0, "recipe_path": "fig.yaml"}),
    ],
)
def test_documented_mcp_recipe_checks(tmp_path, source, tool, expected):
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="curve")
    fr.save(fig, tmp_path / "fig.png", verbose=False)
    plt.close(fig.fig)

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)

    # Assert
    assert {key: response[key] for key in expected} == expected


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_crop_retains_margin(tmp_path, source):
    # Arrange
    import subprocess
    import sys

    from PIL import Image, ImageChops

    with Image.new("RGB", (100, 80), "white") as original:
        original.paste("black", (35, 30, 65, 50))
        original.save(tmp_path / "fig.png", dpi=(254, 254))
    script = tmp_path / "plt_crop.py"
    script.write_text(_read_documented_tool_block(source, "plt_crop"), encoding="utf-8")

    # Act
    subprocess.run([sys.executable, str(script)], cwd=tmp_path, check=True, timeout=30)
    with Image.open(tmp_path / "fig_cropped.png") as cropped:
        size = cropped.size
        content = ImageChops.invert(cropped.convert("RGB")).getbbox()

    # Assert
    assert (size, content) == ((50, 40), (10, 10, 40, 30))


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_discovery_lists_styles(tmp_path, source):
    # Arrange
    tool = "plt_list_styles"

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)

    # Assert
    assert response == {"presets": ["MATPLOTLIB", "SCITEX"], "count": 2}


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_discovery_lists_plot_types(tmp_path, source):
    # Arrange
    tool = "plt_get_plot_types"

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)

    # Assert
    assert (
        "line" in response["plot_types"],
        response["mapping"]["line"],
        "line" in response["categories"]["line_curve"],
    ) == (True, "plot", True)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_diagram_create(tmp_path, source):
    # Arrange
    tool = "diagram_create"

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)

    # Assert
    assert (
        response["success"],
        response["nodes"],
        response["edges"],
        "collect --> plot" in response["mermaid"],
        "collect -> plot" in response["graphviz"],
        all(
            label in response[format_name]
            for format_name in ("mermaid", "graphviz")
            for label in ("Collect data", "Plot results")
        ),
    ) == (True, 2, 1, True, True, True)


@pytest.fixture
def local_diagram_renderer():
    from figrecipe._diagram import get_available_backends

    backends = get_available_backends()
    if not (backends["mermaid-cli"]["available"] or backends["graphviz"]["available"]):
        pytest.skip("A local diagram renderer is required")


@pytest.mark.usefixtures("local_diagram_renderer")
@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_diagram_render(tmp_path, source):
    # Arrange
    from PIL import Image

    # Act
    response = _run_documented_json_tool(tmp_path, source, "diagram_render")
    with Image.open(tmp_path / "diagram.png") as rendered:
        image_format = rendered.format
        channel_extrema = rendered.convert("RGB").getextrema()
        has_content = any(low != high for low, high in channel_extrema)

    # Assert
    assert (
        response["success"],
        response["output_path"],
        image_format,
        has_content,
    ) == (
        True,
        "diagram.png",
        "PNG",
        True,
    )


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
@pytest.mark.parametrize(
    ("backend", "filename", "edge"),
    [
        ("mermaid", "diagram.mmd", "collect --> plot"),
        ("graphviz", "diagram.dot", "collect -> plot"),
    ],
)
def test_documented_mcp_diagram_export(tmp_path, source, backend, filename, edge):
    # Arrange
    yaml_input = _read_documented_tool_block(
        source, "diagram_compile_mermaid", language="yaml"
    )
    (tmp_path / "diagram.yaml").write_text(yaml_input, encoding="utf-8")

    # Act
    response = _run_documented_json_tool(tmp_path, source, f"diagram_compile_{backend}")
    exported = (tmp_path / filename).read_text(encoding="utf-8")

    # Assert
    assert (
        response["success"],
        response["output_path"],
        response[backend],
        edge in exported,
    ) == (True, filename, exported, True)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_diagram_discovery_lists_presets(tmp_path, source):
    # Arrange
    tool = "diagram_list_presets"

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)
    presets = response["presets"]

    # Assert
    assert (
        bool(presets["workflow"]),
        bool(presets["scientific"]),
        response["count"],
    ) == (
        True,
        True,
        len(presets),
    )


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_diagram_discovery_lists_backends(tmp_path, source):
    # Arrange
    tool = "diagram_get_backends"

    # Act
    response = _run_documented_json_tool(tmp_path, source, tool)
    backends = response["backends"]
    available = [info for info in backends.values() if info["available"]]

    # Assert
    assert (
        {"mermaid-cli", "graphviz"} <= backends.keys(),
        "png" in backends["graphviz"]["formats"],
        response["available_count"],
        response["total_count"],
    ) == (True, True, len(available), len(backends))


def test_mcp_start_stdout_is_jsonrpc():
    # Arrange
    import subprocess
    import sys

    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "figrecipe-test", "version": "1"},
        },
    }

    # Act
    completed = subprocess.run(
        [sys.executable, "-m", "figrecipe", "mcp", "start"],
        input=json.dumps(request) + "\n",
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    (reply,) = [json.loads(line) for line in completed.stdout.splitlines()]

    # Assert
    assert (reply["jsonrpc"], reply["id"], reply["result"]["serverInfo"]["name"]) == (
        "2.0",
        1,
        "figrecipe",
    )


def test_mcp_start_dry_run_describes_stdio_with_legacy_options():
    # Arrange
    arguments = ["mcp", "start", "--dry-run", "--host", "localhost", "--port", "9000"]

    # Act
    result = CliRunner().invoke(main, arguments)

    # Assert
    assert (result.exit_code, "stdio" in result.output) == (0, True)


@pytest.mark.parametrize(
    ("path", "start", "end"),
    [
        ("README.md", "<strong>MCP Server</strong>", "</details>"),
        (
            "docs/sphinx/quickstart.rst",
            "\nMCP Server for AI Agents\n",
            "\nStatistical Annotations\n",
        ),
        (
            "docs/sphinx/mcp_spec.rst",
            "\nStarting the MCP Server\n",
            "\nBasic Specification Structure\n",
        ),
        (
            "src/figrecipe/_sphinx_html/_sources/quickstart.rst.txt",
            "\nMCP Server for AI Agents\n",
            "\nStatistical Annotations\n",
        ),
        (
            "src/figrecipe/_sphinx_html/_sources/mcp_spec.rst.txt",
            "\nStarting the MCP Server\n",
            "\nBasic Specification Structure\n",
        ),
        (
            "src/figrecipe/_sphinx_html/quickstart.html",
            'id="mcp-server-for-ai-agents"',
            "</section>",
        ),
        (
            "src/figrecipe/_sphinx_html/mcp_spec.html",
            'id="starting-the-mcp-server"',
            "</section>",
        ),
    ],
)
def test_documented_mcp_setup_starts_with_the_extra(path, start, end):
    # Arrange
    import html
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    page = (root / path).read_text(encoding="utf-8")

    # Act
    section = page.split(start, 1)[1].split(end, 1)[0]
    text = html.unescape(re.sub(r"<[^>]+>", "", section))
    install = text.find('python -m pip install "figrecipe[mcp]"')
    list_tools = text.find("figrecipe mcp list-tools")

    # Assert
    assert (0 <= install < list_tools, "client starts" in text, "stdio" in text) == (
        True,
        True,
        True,
    )


def test_mcp_setup_prints_the_documented_client_command():
    # Arrange
    arguments = ["mcp", "install", "--claude-code"]

    # Act
    result = CliRunner().invoke(main, arguments)
    fragment = result.output.split("\n\n", 1)[1].strip()
    config = json.loads("{" + fragment + "}")

    # Assert
    assert (result.exit_code, config["figrecipe"]) == (
        0,
        {"command": "figrecipe", "args": ["mcp", "start"]},
    )
