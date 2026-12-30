"""Smoke import mirror for figrecipe._api._plot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__api__plot_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._api._plot"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(
    ("plot_type", "dpi", "expected_error"),
    [
        ("unsupported_plot_type", 100, "Unknown plot type"),
        ("line", 0, "dpi must be positive"),
        ("line", 100, None),
    ],
)
def test_declarative_export_keeps_only_preexisting_figures_open(
    tmp_path, plot_type, dpi, expected_error
):
    # Arrange
    import matplotlib.pyplot as plt

    from figrecipe._api._plot import create_figure_from_spec

    previous = set(plt.get_fignums())
    plt.figure()
    existing = set(plt.get_fignums())
    spec = {"plots": [{"type": plot_type, "x": [1, 2], "y": [3, 4]}]}
    message = None

    try:
        # Act
        try:
            create_figure_from_spec(spec, output_path=tmp_path / "plot.png", dpi=dpi)
        except ValueError as exc:
            message = str(exc)

        # Assert
        assert (
            message is None
            if expected_error is None
            else expected_error in (message or ""),
            set(plt.get_fignums()),
        ) == (True, existing)
    finally:
        for number in set(plt.get_fignums()) - previous:
            plt.close(number)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_spec_draws_both_panels(tmp_path, source):
    # Arrange
    import html
    import re
    from pathlib import Path
    from textwrap import dedent

    from ruamel.yaml import YAML

    from figrecipe._api._plot import create_figure_from_spec

    root = Path(__file__).resolve().parents[3]
    if source == "sphinx":
        page = (root / "docs/sphinx/mcp_spec.rst").read_text(encoding="utf-8")
        section = page.split("Using Axes Array", 1)[1].split("MCP Tool Reference", 1)[0]
        example = dedent(section.split(".. code-block:: yaml\n\n", 1)[1])
    else:
        page = (root / "src/figrecipe/_sphinx_html/mcp_spec.html").read_text(
            encoding="utf-8"
        )
        section = page.split('<section id="using-axes-array">', 1)[1]
        code = section.split("<pre>", 1)[1].split("</pre>", 1)[0]
        example = html.unescape(re.sub(r"</?span(?: [^>]*)?>", "", code))
    spec = YAML(typ="safe").load(example)

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "rendered.png")
    panels = result["figure"].fig.axes

    # Assert
    assert [(ax.get_title(), len(ax.lines), len(ax.collections)) for ax in panels] == [
        ("Panel A", 1, 0),
        ("Panel B", 0, 1),
    ]
