"""Smoke import mirror for figrecipe._cli._plot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__cli__plot_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._plot"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_save_recipe_keeps_the_default_input_spec(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    original = "plots: [{type: line, x: [0, 1], y: [0, 2]}]\n"
    spec.write_text(original, encoding="utf-8")
    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "--save-recipe"])
    # Assert
    assert (
        result.exit_code,
        spec.read_text(encoding="utf-8"),
        (tmp_path / "spec.plot.png").is_file(),
        (tmp_path / "spec.plot.yaml").is_file(),
    ) == (0, original, True, True), result.output


def test_cli_reference_plots_csv_and_saves_the_recipe(tmp_path):
    # Arrange
    import re
    import shlex
    import subprocess
    import sys
    import textwrap
    from pathlib import Path

    import figrecipe as fr

    root = Path(__file__).resolve().parents[3]
    docs = (root / "docs/sphinx/cli_reference.rst").read_text(encoding="utf-8")
    section = docs.split("\nplot\n", 1)[1].split("\nreproduce\n", 1)[0]
    blocks = {
        language: textwrap.dedent(contents)
        for language, contents in re.findall(
            r"^\.\. code-block:: (text|yaml)\n\n((?:^   .+\n)+)", section, re.M
        )
    }
    command = re.search(r"^   (figrecipe plot .+)$", section, re.M)[1]

    # Act
    (tmp_path / "measurements.csv").write_text(blocks["text"], encoding="utf-8")
    (tmp_path / "spec.yaml").write_text(blocks["yaml"], encoding="utf-8")
    subprocess.run(
        [sys.executable, "-m", *shlex.split(command)], cwd=tmp_path, check=True
    )
    output = (tmp_path / "output.png").read_bytes()
    trace = fr.extract_data(tmp_path / "output.yaml")["measurements"]

    # Assert
    assert (
        output[:8],
        trace["x"].tolist(),
        trace["y"].tolist(),
    ) == (b"\x89PNG\r\n\x1a\n", [0, 1, 2], [1.0, 2.5, 2.0])


def test_save_recipe_refuses_an_explicit_input_collision(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    original = "plots: [{type: line, x: [0, 1], y: [0, 2]}]\n"
    spec.write_text(original, encoding="utf-8")
    image = tmp_path / "spec.png"
    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "--save-recipe", "-o", str(image)]
    )
    # Assert
    assert (
        result.exit_code,
        "would overwrite the input spec" in result.output,
        spec.read_text(encoding="utf-8"),
        image.exists(),
    ) == (1, True, original, False), result.output


@pytest.mark.parametrize(
    ("entry", "method", "expected_id"),
    [
        ("type: line, id: measurements, x: [0, 1], y: [0, 2]", "plot", "measurements"),
        ("type: line, id: '12', x: [0, 1], y: [0, 2]", "plot", "12"),
        ("type: line, x: [0, 1], y: [0, 2]", "plot", "plot_000"),
        ("type: stx_fillv, id: window, x: [0], y: [1]", "stx_fillv", "window"),
    ],
    ids=["named-line", "quoted-numeric", "automatic-line", "named-span"],
)
def test_plot_preserves_recipe_trace_ids(tmp_path, entry, method, expected_id):
    # Arrange
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text(f"plots: [{{{entry}}}]\n", encoding="utf-8")
    output = tmp_path / "result.png"

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "--save-recipe"]
    )
    info = fr.info(output.with_suffix(".yaml"))
    ids = [call["id"] for call in info["calls"] if call["function"] == method]

    # Assert
    assert (result.exit_code, ids) == (0, [expected_id]), result.output


def test_plot_explains_unquoted_numeric_trace_id(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "plots: [{type: line, id: 12, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8"
    )

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "--save-recipe"])

    # Assert
    assert (
        result.exit_code,
        "Quote a numeric ID in YAML." in result.output,
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, ["spec.yaml"]), result.output


@pytest.mark.parametrize(
    ("blocked_name", "output_name", "flags", "exit_code"),
    [
        ("export", "export", [], 2),
        ("export.png", "export", [], 1),
        ("export.yaml", "export.png", ["--save-recipe"], 1),
    ],
    ids=["explicit-directory", "derived-image", "paired-recipe"],
)
def test_plot_rejects_output_directories_before_writing(
    tmp_path, blocked_name, output_name, flags, exit_code
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    blocked = tmp_path / blocked_name
    blocked.mkdir()
    marker = blocked / "keep"
    marker.write_bytes(b"existing data")

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(tmp_path / output_name), *flags]
    )

    # Assert
    assert (
        result.exit_code,
        str(blocked) in result.output,
        "is a directory" in result.output.lower(),
        sorted(path.name for path in tmp_path.iterdir()),
        marker.read_bytes(),
    ) == (exit_code, True, True, sorted([blocked_name, spec.name]), b"existing data")


@pytest.mark.parametrize("dpi", ["0", "-10"])
def test_plot_rejects_non_positive_dpi(tmp_path, dpi):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    output = tmp_path / "plot.png"

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "--dpi", dpi]
    )

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--dpi'" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


@pytest.mark.parametrize(
    ("name", "options", "expected_name", "signatures"),
    [
        ("output", [], "output.png", (b"\x89PNG",)),
        ("output", ["-f", "pdf", "--save-recipe"], "output.pdf", (b"%PDF",)),
        ("output.pdf", [], "output.pdf", (b"%PDF",)),
        ("output.yaml", [], "output.png", (b"\x89PNG",)),
        ("output.custom", [], "output.png", (b"\x89PNG",)),
        ("output.jpeg", [], "output.jpeg", (b"\xff\xd8\xff",)),
        ("output", ["--format", "jpeg"], "output.jpeg", (b"\xff\xd8\xff",)),
        ("output", ["--format", "eps"], "output.eps", (b"%!PS-Adobe",)),
        ("output", ["--format", "tiff"], "output.tiff", (b"II*\x00", b"MM\x00*")),
    ],
)
def test_plot_reports_the_requested_image_format(
    tmp_path, name, options, expected_name, signatures
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    output = tmp_path / name
    expected = tmp_path / expected_name

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "-o", str(output), *options])

    # Assert
    assert (
        result.exit_code,
        f"Saved: {expected}" in result.output,
        expected.is_file() and expected.read_bytes()[:16].startswith(signatures),
    ) == (0, True, True), result.output


def test_plot_rejects_conflicting_format_and_extension(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    output = tmp_path / "output.png"

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "-f", "pdf"]
    )

    # Assert
    assert (
        result.exit_code,
        "does not match --format" in result.output,
        output.exists(),
    ) == (
        2,
        True,
        False,
    ), result.output


@pytest.mark.parametrize(
    ("filename", "contents", "options", "reason"),
    [
        ("empty.yaml", "", [], "top-level mapping"),
        ("list.yaml", "- type: line\n", ["--style", "SCITEX"], "top-level mapping"),
        ("list.json", "[]", [], "top-level mapping"),
        ("plots.yaml", "plots: {type: line}\n", [], "plots must be a list"),
        ("entry.yaml", "plots: [line]\n", [], "plots[0] must be a mapping"),
        ("axes.yaml", "axes: {row: 0}\n", [], "axes must be a list"),
        ("panel.yaml", "subplots: [left]\n", [], "subplots[0] must be a mapping"),
        (
            "nested.yaml",
            "subplots: [{plots: [{type: line}, null]}]\n",
            [],
            "subplots[0].plots[1] must be a mapping",
        ),
        (
            "figure.yaml",
            "figure: wide\n",
            ["--style", "SCITEX"],
            "'figure' must be a mapping",
        ),
    ],
)
def test_plot_explains_a_malformed_specification(
    tmp_path, filename, contents, options, reason
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / filename
    spec.write_text(contents, encoding="utf-8")
    output = tmp_path / "output.png"

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "-o", str(output), *options])

    # Assert
    assert (
        result.exit_code,
        filename in result.output,
        reason in result.output,
        output.exists(),
    ) == (1, True, True, False), result.output


@pytest.mark.parametrize(
    ("position", "expected"),
    [
        ({"row": 0, "col": -1}, "row 0, col -1 is outside the 1 by 2 grid"),
        ({"row": 0, "col": 2}, "row 0, col 2 is outside the 1 by 2 grid"),
        ({"panel": "-1,0"}, "row -1, col 0 is outside the 1 by 2 grid"),
        ({"row": 0, "col": True}, "row and col must be zero-based integers"),
        ({"panel": "0,1,2"}, "panel must be a row or 'row,col' string"),
    ],
)
def test_plot_rejects_invalid_panel_position_without_writing(
    tmp_path, position, expected
):
    # Arrange
    import yaml
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    image = tmp_path / "figure.png"
    spec.write_text(
        yaml.safe_dump(
            {
                "figure": {"nrows": 1, "ncols": 2},
                "axes": [{**position, "plots": [{"type": "line", "y": [1, 3]}]}],
            }
        ),
        encoding="utf-8",
    )
    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(image), "--save-recipe"]
    )
    # Assert
    assert (
        result.exit_code,
        expected in result.output,
        image.exists(),
        image.with_suffix(".yaml").exists(),
        (tmp_path / "figure_data").exists(),
    ) == (1, True, False, False, False), result.output


def test_fill_between_csv_first_bound_matches_inline_values(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    (tmp_path / "values.csv").write_text(
        "time,signal,base\n0,0,0.0\n1,1,0.2\n2,2,0.4\n3,1,0.2\n4,0,0.0\n",
        encoding="utf-8",
    )
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "plots: [{type: fill_between, data_file: values.csv, "
        "x: time, y1: signal, y2: base}]\n",
        encoding="utf-8",
    )
    reference = tmp_path / "reference.yaml"
    reference.write_text(
        "plots: [{type: fill_between, x: [0, 1, 2, 3, 4], "
        "y1: [0, 1, 2, 1, 0], y2: [0.0, 0.2, 0.4, 0.2, 0.0]}]\n",
        encoding="utf-8",
    )
    expected = tmp_path / "expected.png"
    runner = CliRunner()
    runner.invoke(
        main, ["plot", str(reference), "-o", str(expected)], catch_exceptions=False
    )

    # Act
    output = tmp_path / "figure.png"
    result = runner.invoke(main, ["plot", str(spec), "-o", str(output)])

    # Assert
    assert (result.exit_code, output.read_bytes() if output.exists() else None) == (
        0,
        expected.read_bytes(),
    ), result.output


@pytest.mark.parametrize(
    "p_value", ["-0.003", "1.01", ".nan", ".inf", "true", '"0.003"']
)
def test_plot_rejects_invalid_p_values_without_writing(tmp_path, p_value):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "plots: [{type: bar, x: [0, 1], y: [2, 3]}]\n"
        f"stat_annotations: [{{x1: 0, x2: 1, y: 4, p_value: {p_value}}}]\n",
        encoding="utf-8",
    )
    output = tmp_path / "figure.png"

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "--save-recipe"]
    )

    # Assert
    assert (
        result.exit_code,
        "p_value must be a number between 0 and 1" in result.output,
        output.exists(),
        output.with_suffix(".yaml").exists(),
        (tmp_path / "figure_data").exists(),
    ) == (1, True, False, False, False), result.output


@pytest.mark.parametrize("kind", ["contour", "heatmap", "second-heatmap", "no-scale"])
def test_declarative_color_scale_is_preserved_on_replay(tmp_path, kind):
    # Arrange
    import json

    from click.testing import CliRunner

    from figrecipe._cli import main

    heatmap = {"type": "heatmap", "data": [[0, 1], [2, 3]], "cmap": "viridis"}
    without_scale = dict(heatmap, colorbar=False)
    contour = {
        "type": "contourf",
        "x": [0, 1, 2],
        "y": [0, 1, 2],
        "z": [[0, 1, 0], [1, 3, 2], [0, 2, 4]],
        "levels": [0, 1, 2, 3, 4],
        "cmap": "coolwarm",
    }
    second = {"type": "heatmap", "data": [[10, 20], [30, 40]], "cmap": "plasma"}
    plots = {
        "contour": [contour],
        "heatmap": [heatmap],
        "second-heatmap": [without_scale, second],
        "no-scale": [without_scale],
    }[kind]
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"plots": plots}), encoding="utf-8")
    runner = CliRunner()
    original, replay = tmp_path / "figure.png", tmp_path / "replay.png"
    saved = runner.invoke(
        main, ["plot", str(spec), "-o", str(original), "--save-recipe"]
    )

    # Act
    result = runner.invoke(
        main, ["reproduce", str(original.with_suffix(".yaml")), "-o", str(replay)]
    )

    # Assert
    assert (
        saved.exit_code,
        result.exit_code,
        replay.exists() and replay.read_bytes(),
    ) == (
        0,
        0,
        original.read_bytes(),
    ), saved.output + result.output


@pytest.fixture
def csv_spec(tmp_path, request):
    import json

    section, working_copy = request.param
    spec_folder = tmp_path / "portable"
    spec_folder.mkdir()
    (spec_folder / "values.csv").write_text("time,value\n1,4\n2,9\n", encoding="utf-8")
    if working_copy:
        (tmp_path / "values.csv").write_text("time,value\n1,7\n2,8\n", encoding="utf-8")
    plot = {"type": "line", "data_file": "values.csv", "x": "time", "y": "value"}
    contents = (
        {"plots": [plot]} if section == "plots" else {section: [{"plots": [plot]}]}
    )
    (spec_folder / "spec.json").write_text(json.dumps(contents), encoding="utf-8")
    return "portable/spec.json", [7, 8] if working_copy else [4, 9]


@pytest.mark.parametrize(
    "csv_spec",
    [("plots", False), ("axes", False), ("subplots", False), ("plots", True)],
    ids=["plots", "axes", "subplots", "cwd-precedence"],
    indirect=True,
)
def test_plot_finds_relative_csv_data(tmp_path, csv_spec):
    # Arrange
    import subprocess
    import sys

    import matplotlib.pyplot as plt

    import figrecipe as fr

    spec, expected = csv_spec
    # Act
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "plot",
            spec,
            "-o",
            "output.png",
            "--save-recipe",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    fig, ax = fr.reproduce(tmp_path / "output.yaml")
    try:
        values = list(ax.lines[0].get_ydata())
    finally:
        plt.close(fig.fig)

    # Assert
    assert (result.returncode, values) == (0, expected), result.stderr


@pytest.mark.parametrize("suffix", [".npy", ".npz", ".csv"])
def test_plot_identifies_missing_standalone_data_file(tmp_path, suffix):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    folder = tmp_path / "portable"
    folder.mkdir()
    spec = folder / "figure.yaml"
    data_file = spec.with_name(f"values{suffix}")
    spec.write_text(
        f"plots: [{{type: line, x: [0, 1], y: {data_file.name}}}]\n",
        encoding="utf-8",
    )

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec)])

    # Assert
    assert (
        result.exit_code,
        "Plot data file was not found" in result.output,
        str(data_file) in result.output,
        spec.with_suffix(".png").exists(),
    ) == (1, True, True, False), result.output


@pytest.mark.parametrize(
    "entry",
    [
        "type: bar, x: sample.csv, y: 3",
        "type: barh, x: sample.csv, y: 3",
        "type: line, x: sample.csv, y: 3",
        "type: line, x: 3, y: sample.csv, xerr: 0.1",
    ],
)
def test_plot_accepts_a_filename_as_a_scalar_category(tmp_path, entry):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "figure.yaml"
    spec.write_text(
        f"plots: [{{{entry}}}]\n",
        encoding="utf-8",
    )

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec)])

    # Assert
    assert (result.exit_code, spec.with_suffix(".png").exists()) == (
        0,
        True,
    ), result.output


def test_plot_reads_standalone_data_beside_spec(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "figure.yaml"
    data_file = spec.with_name("portable_plot_values.csv")
    data_file.write_text("4\n7\n", encoding="utf-8")
    spec.write_text(
        f"plots: [{{type: line, x: [0, 1], y: {data_file.name}}}]\n",
        encoding="utf-8",
    )

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec)])

    # Assert
    assert (result.exit_code, spec.with_suffix(".png").exists()) == (
        0,
        True,
    ), result.output


@pytest.mark.parametrize("export", [False, True])
def test_plot_preview_only_exports_when_requested(tmp_path, export):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    output = tmp_path / "spec.png"
    options = ["-o", str(output)] if export else []

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "--show", *options])

    # Assert
    assert (
        result.exit_code,
        output.is_file(),
        f"Saved: {output}" in result.output,
    ) == (0, export, export), result.output


def test_plot_preview_guards_the_input_when_exporting_a_recipe(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.yaml"
    original = "plots: [{type: line, x: [0, 1], y: [0, 2]}]\n"
    spec.write_text(original, encoding="utf-8")
    output = tmp_path / "spec.png"

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "--show", "--save-recipe", "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "would overwrite the input spec" in result.output,
        spec.read_text(encoding="utf-8"),
        output.exists(),
    ) == (1, True, original, False), result.output
