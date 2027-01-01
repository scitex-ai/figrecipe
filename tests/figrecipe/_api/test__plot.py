"""Smoke import mirror for figrecipe._api._plot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import numpy as np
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
    ("coordinates", "expected"),
    [
        ({"x": 0, "y": 0}, [[0, 0]]),
        ({"x": np.array([0, 1]), "y": np.array([2, 3])}, [[0, 2], [1, 3]]),
        ({"x": None}, [[4, 5]]),
    ],
    ids=["zero", "numpy-arrays", "nested-fallback"],
)
def test_declarative_line_keeps_explicit_coordinates(tmp_path, coordinates, expected):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = {"plots": [{"type": "line", "data": {"x": [4], "y": [5]}, **coordinates}]}

    # Act
    figure = create_figure_from_spec(spec, output_path=tmp_path / "line.png")["figure"]
    line = figure.fig.axes[0].lines[0]

    # Assert
    assert line.get_xydata().tolist() == expected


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


def _read_documented_mcp_spec(source, heading, block=1):
    import html
    import re
    from pathlib import Path
    from textwrap import dedent

    from ruamel.yaml import YAML

    root = Path(__file__).resolve().parents[3]
    if source == "sphinx":
        page = (root / "docs/sphinx/mcp_spec.rst").read_text(encoding="utf-8")
        section = page.split(f"\n{heading}\n", 1)[1]
        body = section.split(".. code-block:: yaml\n\n", block)[block]
        example = dedent(re.split(r"^[^\s]", body, maxsplit=1, flags=re.MULTILINE)[0])
    else:
        page = (root / "src/figrecipe/_sphinx_html/mcp_spec.html").read_text(
            encoding="utf-8"
        )
        anchor = heading.lower().replace(" ", "-")
        section = page.split(f'<section id="{anchor}">', 1)[1]
        code = section.split("<pre>", block)[block].split("</pre>", 1)[0]
        example = html.unescape(re.sub(r"</?span(?: [^>]*)?>", "", code))
    return YAML(typ="safe").load(example)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_spec_draws_both_panels(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Using Axes Array")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "rendered.png")
    panels = result["figure"].fig.axes

    # Assert
    assert [(ax.get_title(), len(ax.lines), len(ax.collections)) for ax in panels] == [
        ("Panel A", 1, 0),
        ("Panel B", 0, 1),
    ]


def test_documented_cli_panels_replay_at_the_same_pixels(tmp_path):
    # Arrange
    import subprocess
    import sys

    import yaml
    from PIL import Image

    spec = _read_documented_mcp_spec("sphinx", "Using Axes Array")
    (tmp_path / "spec.yaml").write_text(yaml.safe_dump(spec), encoding="utf-8")
    command = [sys.executable, "-m", "figrecipe"]

    # Act
    subprocess.run(
        [*command, "plot", "spec.yaml", "-o", "figure.png", "--save-recipe"],
        cwd=tmp_path,
        check=True,
    )
    subprocess.run(
        [*command, "reproduce", "figure.yaml", "-o", "replay.png"],
        cwd=tmp_path,
        check=True,
    )
    with (
        Image.open(tmp_path / "figure.png") as original,
        Image.open(tmp_path / "replay.png") as replay,
    ):
        # The top-left corner contains the A label, clear of the title and axes.
        label = original.crop((0, 0, original.width // 10, original.height // 12))
        has_label_ink = label.convert("L").getextrema()[0] < 128
        actual = (replay.size, replay.convert("RGBA").tobytes())
        expected = (original.size, original.convert("RGBA").tobytes())

    # Assert
    assert (has_label_ink, actual) == (True, expected)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_panels_export_without_overlaps(tmp_path, source):
    # Arrange
    import warnings

    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Using Axes Array")

    # Act
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", UserWarning)
        create_figure_from_spec(spec, output_path=tmp_path / "panels.png")

    # Assert
    assert [
        str(warning.message)
        for warning in caught
        if str(warning.message).startswith("Figure-quality conflict detected")
    ] == []


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_spec_sets_axes_dimensions(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec
    from figrecipe._utils._dimension_info import get_dimension_info

    spec = _read_documented_mcp_spec(source, "Basic Specification Structure")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "rendered.png")
    fig = result["figure"].fig
    dimensions = get_dimension_info(fig, fig.axes[0])

    # Assert
    assert dimensions["axes_size_mm"] == pytest.approx([90, 55], abs=0.2)


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_mcp_spec_honors_legend_options(tmp_path, source):
    # Arrange
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Basic Specification Structure")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "legend.png")
    fig = result["figure"].fig
    ax = fig.axes[0]
    legend = ax.get_legend()
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    bounds = legend.get_window_extent(canvas.get_renderer())

    # Assert
    assert (bounds.x1 < ax.bbox.x0 + ax.bbox.width / 2, legend.get_frame_on()) == (
        True,
        True,
    )


@pytest.mark.parametrize(
    ("setting", "visible"), [(True, True), (False, False), ({}, False)]
)
def test_plot_legend_toggle_keeps_its_behavior(tmp_path, setting, visible):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = {
        "plots": [{"type": "line", "x": [1, 2], "y": [3, 4], "label": "samples"}],
        "legend": setting,
    }

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "legend.png")

    # Assert
    assert (result["figure"].fig.axes[0].get_legend() is not None) == visible


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_vertical_bars_draw_the_listed_values(tmp_path, source):
    # Arrange
    import warnings

    from matplotlib.colors import to_rgba

    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Bar Plot")

    # Act
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", UserWarning)
        result = create_figure_from_spec(spec, output_path=tmp_path / "vertical.png")
    bars = result["figure"].fig.axes[0].patches

    # Assert
    assert (
        [bar.get_height() for bar in bars],
        {bar.get_facecolor() for bar in bars},
        [
            str(w.message)
            for w in caught
            if "not a SCITEX named color" in str(w.message)
        ],
    ) == ([10, 20, 15, 25], {to_rgba("steelblue")}, [])


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_horizontal_bars_use_the_listed_labels_and_lengths(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Bar Plot", block=2)

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "horizontal.png")
    ax = result["figure"].fig.axes[0]

    # Assert
    assert (
        [bar.get_width() for bar in ax.patches],
        [tick.get_text() for tick in ax.get_yticklabels()],
    ) == ([10, 20, 15, 25], ["A", "B", "C", "D"])


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_csv_scatter_draws_the_input_points(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "CSV Data Input")
    scatter = spec["plots"][0]
    data_file = tmp_path / scatter["data_file"]
    data_file.write_text("time_seconds,signal_amplitude\n0,0.4\n1,1.2\n2,0.8\n")

    # Act
    result = create_figure_from_spec(
        spec, output_path=tmp_path / "scatter.png", data_directory=tmp_path
    )
    points = result["figure"].fig.axes[0].collections

    # Assert
    assert [xy for artist in points for xy in artist.get_offsets().tolist()] == [
        [0, 0.4],
        [1, 1.2],
        [2, 0.8],
    ]


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_contour_renders_the_grid(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Contour Plot")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "contour.png")
    ax = result["figure"].fig.axes[0]

    # Assert
    assert (bool(ax.collections), tuple(ax.get_xlim()), tuple(ax.get_ylim())) == (
        True,
        (0, 2),
        (0, 2),
    )


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_histogram_counts_numeric_samples(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Histogram")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "histogram.png")
    bars = result["figure"].fig.axes[0].patches

    # Assert
    assert [(bar.get_x(), bar.get_height()) for bar in bars] == [
        (1, 2),
        (1.5, 4),
        (2, 3),
        (2.5, 2),
    ]


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_stat_annotations_span_the_listed_bars(tmp_path, source):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Statistical Annotations")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "brackets.png")
    ax = result["figure"].fig.axes[0]
    spans = [tuple(line.get_xdata()) for line in ax.lines]

    # Assert
    assert (
        [bar.get_height() for bar in ax.patches],
        [(left, right) for left, right in spans if left != right],
        [label.get_text() for label in ax.texts],
    ) == ([2, 3, 4], [(0, 1), (0, 2)], ["**", "ns"])


@pytest.mark.parametrize("source", ["sphinx", "bundled"])
def test_documented_violins_show_the_three_input_groups(tmp_path, source):
    # Arrange
    from matplotlib.collections import PolyCollection

    from figrecipe._api._plot import create_figure_from_spec

    spec = _read_documented_mcp_spec(source, "Violin Plot")

    # Act
    result = create_figure_from_spec(spec, output_path=tmp_path / "violin.png")
    ax = result["figure"].fig.axes[0]
    bodies = [body for body in ax.collections if isinstance(body, PolyCollection)]
    centers = [
        (path.vertices[:, 1].min() + path.vertices[:, 1].max()) / 2
        for body in bodies
        for path in body.get_paths()
    ]

    # Assert
    assert (centers, ax.get_xticks().tolist()) == (pytest.approx([2, 5, 8]), [1, 2, 3])
