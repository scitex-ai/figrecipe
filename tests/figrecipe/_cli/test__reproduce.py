"""Smoke import mirror for figrecipe._cli._reproduce.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__cli__reproduce_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._reproduce"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize("command", ["reproduce", "validate", "info"])
def test_recipe_commands_reject_a_plot_specification(tmp_path, command):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source = tmp_path / "spec.yaml"
    source.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    # Act
    result = CliRunner().invoke(main, [command, str(source)])
    # Assert
    assert (
        result.exit_code,
        "figrecipe plot" in result.output,
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, [source.name]), result.output


@pytest.mark.parametrize("yaml", ["title: notes\n", "- unrelated\n", "axes: wrong\n"])
def test_validation_rejects_unrelated_yaml(tmp_path, yaml):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source = tmp_path / "notes.yaml"
    source.write_text(yaml, encoding="utf-8")
    # Act
    result = CliRunner().invoke(main, ["validate", str(source)])
    # Assert
    assert (
        result.exit_code,
        "Expected a FigRecipe YAML recipe" in result.output,
    ) == (1, True), result.output


@pytest.fixture
def recorded_line(tmp_path):
    import matplotlib.pyplot as plt

    import figrecipe as fr

    path = tmp_path / "line.yaml"
    fig, ax = fr.subplots()
    ax.plot([0, 1], [1, 3], id="line")
    try:
        fig.save_recipe(path)
    finally:
        plt.close(fig.fig)
    return path


@pytest.mark.parametrize(
    ("output_name", "options", "expected_name", "signatures"),
    [
        ("export", ["-f", "svg"], "export.svg", (b"<svg",)),
        ("export.pdf", [], "export.pdf", (b"%PDF",)),
        ("export.jpg", [], "export.jpg", (b"\xff\xd8\xff",)),
        ("export", ["--format", "jpeg"], "export.jpeg", (b"\xff\xd8\xff",)),
        ("export", ["--format", "eps"], "export.eps", (b"%!PS-Adobe",)),
        ("export", ["--format", "tiff"], "export.tiff", (b"II*\x00", b"MM\x00*")),
    ],
)
def test_reproduce_reports_the_exported_image_format(
    recorded_line, tmp_path, output_name, options, expected_name, signatures
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / output_name
    expected = tmp_path / expected_name
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), *options]
    )
    # Assert
    exported_header = expected.read_bytes()[:1024] if expected.is_file() else b""
    assert (
        result.exit_code,
        f"Saved: {expected}" in result.stdout,
        any(signature in exported_header for signature in signatures),
    ) == (0, True, True), result.output


@pytest.mark.parametrize("dpi", ["0", "-10"])
def test_reproduce_rejects_non_positive_dpi(recorded_line, tmp_path, dpi):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / "export.png"

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), "--dpi", dpi]
    )

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--dpi'" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


def test_reproduce_refuses_conflicting_format_and_extension(recorded_line, tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / "export.png"
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), "-f", "svg"]
    )
    # Assert
    assert (
        result.exit_code,
        "does not match" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


@pytest.mark.parametrize(
    "requested_name, directory_name",
    [
        ("export", "export"),
        ("export.png", "export.png"),
        ("export", "export.png"),
        ("export", "export.yaml"),
    ],
)
def test_reproduce_rejects_directory_output_without_writing(
    recorded_line, requested_name, directory_name
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    directory = recorded_line.with_name(directory_name)
    directory.mkdir()
    before = set(recorded_line.parent.iterdir())
    output = recorded_line.with_name(requested_name)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "is a directory" in result.output,
        set(recorded_line.parent.iterdir()),
    ) == (2, True, before), result.output


def test_reproduce_refuses_to_overwrite_the_input_recipe(recorded_line):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    before = recorded_line.read_bytes()
    output = recorded_line.with_suffix(".png")
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output)]
    )
    # Assert
    assert (
        result.exit_code,
        "would overwrite" in result.output,
        recorded_line.read_bytes(),
        output.exists(),
    ) == (2, True, before, False), result.output


def test_reproduce_refuses_alias_between_image_and_recipe(recorded_line):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    image = recorded_line.with_name("export.png")
    recipe = image.with_suffix(".yaml")
    target = image.with_name("shared")
    image.symlink_to(target.name)
    recipe.symlink_to(target.name)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(image)]
    )

    # Assert
    assert (
        result.exit_code,
        "outputs conflict" in result.output,
        target.exists(),
    ) == (
        2,
        True,
        False,
    ), result.output


@pytest.mark.parametrize(
    "caption, status, conflict, yaml_written, prefix",
    [
        ("A figure caption", 2, True, False, b"existing"),
        ("", 0, False, True, b"\x89PNG"),
    ],
)
def test_reproduce_protects_image_from_caption_alias(
    tmp_path, caption, status, conflict, yaml_written, prefix
):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    fig, ax = fr.subplots()
    ax.plot([0, 1], [1, 3], id="line")
    fig.set_caption(caption)
    try:
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    image = tmp_path / "export.png"
    image.write_bytes(b"existing output")
    image.with_suffix(".tex").hardlink_to(image)

    # Act
    result = CliRunner().invoke(main, ["reproduce", str(source), "-o", str(image)])

    # Assert
    assert (
        result.exit_code,
        "outputs conflict" in result.output,
        image.with_suffix(".yaml").exists(),
        image.read_bytes().startswith(prefix),
    ) == (status, conflict, yaml_written, True), result.output


def _yml_recipe_source(recipe, source_name):
    source = recipe.with_name(source_name)
    if source != recipe:
        source.symlink_to(recipe.name)
    return source


@pytest.mark.parametrize(
    "source_name, image_name, output_name, status, refused, output_exists",
    [
        ("source.yml", "source.png", "source.png", 2, True, True),
        ("source.yml", "source.png", "source.pdf", 2, True, False),
        ("alias.yml", "alias.png", "alias.png", 2, True, True),
        ("source.yml", "source.png", "replayed.pdf", 0, False, True),
    ],
)
def test_reproduce_keeps_image_and_data_beside_yml_recipe(
    tmp_path, source_name, image_name, output_name, status, refused, output_exists
):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    recipe = tmp_path / "source.yml"
    original = tmp_path / image_name
    output = tmp_path / output_name
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 3], id="line")
        fig.fig.savefig(original, dpi=72)
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)
    source_files = [recipe, original, *(tmp_path / "source_data").glob("*.csv")]
    before = {path: path.read_bytes() for path in source_files}
    source = _yml_recipe_source(recipe, source_name)

    # Act
    result = CliRunner().invoke(main, ["reproduce", str(source), "-o", str(output)])

    # Assert
    # The same-name PNG already exists. A PDF is created only at a distinct name.
    expected = (True, status, refused, before, False, output_exists)
    assert (
        len(source_files) > 2,
        result.exit_code,
        "would overwrite" in result.output,
        {path: path.read_bytes() for path in source_files},
        any(path.with_suffix(".yaml").exists() for path in (recipe, source)),
        output.exists(),
    ) == expected, result.output


@pytest.fixture
def incomplete_recipe(recorded_line):
    text = recorded_line.read_text(encoding="utf-8")
    changed = text.replace("function: plot", "function: unavailable_plot_tool", 1)
    assert changed != text
    recipe = recorded_line.with_name("incomplete.yaml")
    recipe.write_text(changed, encoding="utf-8")
    return recipe


@pytest.mark.parametrize("command", ["reproduce", "validate"])
def test_incomplete_replay_fails_with_the_skipped_operation(incomplete_recipe, command):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    image = incomplete_recipe.with_suffix(".reproduced.png")
    # Act
    result = CliRunner().invoke(main, [command, str(incomplete_recipe)])
    # Assert
    assert (
        result.exit_code,
        "incomplete" in result.output,
        "unavailable_plot_tool" in result.output,
        image.exists(),
    ) == (1, True, True, False), result.output


def test_validation_result_records_an_incomplete_replay(incomplete_recipe):
    # Arrange
    from figrecipe import validate

    # Act
    result = validate(incomplete_recipe)
    # Assert
    assert (
        result.valid,
        len(result.replay_warnings),
        "unavailable_plot_tool" in result.message,
    ) == (False, 1, True)


@pytest.fixture(params=["separate", "single"])
def recipe_with_aliased_data(request, tmp_path):
    from matplotlib import pyplot as plt

    import figrecipe as fr

    source = tmp_path / "series.yml"
    fig, ax = fr.subplots()
    try:
        ax.plot(list(range(150)), list(range(150)), id="line")
        fig.save_recipe(source, csv_format=request.param)
    finally:
        plt.close(fig.fig)
    source_data = tmp_path / "series_data"
    if request.param == "single":
        source_data.mkdir()
        (source_data / "series.csv").write_bytes(
            source.with_suffix(".csv").read_bytes()
        )
        source.write_text(
            source.read_text(encoding="utf-8").replace(
                "csv_path: series.csv", "csv_path: series_data/series.csv"
            ),
            encoding="utf-8",
        )
    before = {file.name: file.read_bytes() for file in source_data.iterdir()}
    output = tmp_path / "series.png"
    alias = tmp_path / "renamed.yml"
    alias.write_bytes(source.read_bytes())
    return alias, source_data, before, output


def test_reproduce_refuses_to_write_into_input_recipe_data(recipe_with_aliased_data):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source, source_data, before, output = recipe_with_aliased_data

    # Act
    result = CliRunner().invoke(main, ["reproduce", str(source), "-o", str(output)])

    # Assert
    after = {file.name: file.read_bytes() for file in source_data.iterdir()}
    assert (
        result.exit_code,
        output.exists(),
        "source data directory" in result.output,
        bool(before),
        after,
    ) == (2, False, True, True, before), result.output


def test_reproduce_current_bundle_directory_uses_its_full_name(recorded_line):
    # Arrange
    import shutil
    import subprocess
    import sys

    bundle = recorded_line.parent / "science.figure"
    bundle.mkdir()
    (bundle / "recipe.yaml").write_bytes(recorded_line.read_bytes())
    shutil.copytree(recorded_line.parent / "line_data", bundle / "line_data")

    # Act
    result = subprocess.run(
        [sys.executable, "-m", "figrecipe", "reproduce", "."],
        cwd=bundle,
        capture_output=True,
        text=True,
        check=False,
    )

    # Assert
    output = bundle.with_name("science.figure.reproduced.png")
    assert (result.returncode, output.is_file()) == (0, True), result.stderr


@pytest.mark.parametrize("extension", ["png", "yaml"])
def test_reproduce_preserves_input_csv_linked_to_destination(recorded_line, extension):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    backing_file = next(recorded_line.parent.rglob("*.csv"))
    before = backing_file.read_bytes()
    output = recorded_line.with_name("export.png")
    output.with_suffix(f".{extension}").hardlink_to(backing_file)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        backing_file.read_bytes(),
        sorted(path.name for path in output.parent.glob("export*")),
    ) == (2, True, before, [f"export.{extension}"]), result.output


@pytest.mark.parametrize(
    "link_method, status, refused, generated",
    [("hardlink_to", 2, True, False), ("symlink_to", 0, False, True)],
)
def test_reproduce_preserves_input_csv_linked_to_output_backing_file(
    tmp_path, link_method, status, refused, generated
):
    # Arrange
    import matplotlib.pyplot as plt
    import numpy as np
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    figure, axes = fr.subplots()
    try:
        dates = np.datetime64("2026-01-01") + np.arange(100)
        axes.plot(dates, np.arange(100), id="line")
        figure.save_recipe(source)
    finally:
        plt.close(figure.fig)
    input_csv = tmp_path / "source_data" / "line_y.csv"
    before = input_csv.read_bytes()
    output_csv = tmp_path / "export_data" / "line_x.csv"
    output_csv.parent.mkdir()
    getattr(output_csv, link_method)(input_csv)
    output = tmp_path / "export.png"
    original_inode = output_csv.lstat().st_ino

    # Act
    result = CliRunner().invoke(main, ["reproduce", str(source), "-o", str(output)])

    # Assert
    assert (
        result.exit_code,
        "overwrite a source file" in result.output,
        input_csv.read_bytes(),
        output_csv.lstat().st_ino,
        output.exists(),
        output_csv.with_stem("line_x_2").exists(),
    ) == (status, refused, before, original_inode, generated, generated), result.output


def test_reproduce_preserves_editable_svg_mathtext(tmp_path):
    # Arrange
    from xml.etree import ElementTree

    import matplotlib as mpl
    from click.testing import CliRunner
    from matplotlib import pyplot as plt

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.svg"
    replayed = tmp_path / "replayed.svg"
    with mpl.rc_context():
        fig, ax = fr.subplots()
        try:
            mpl.rcParams["svg.fonttype"] = "none"
            ax.plot([0, 1, 2], [0, 1, 4])
            ax.set_xlabel(r"Time $t$ (s)")
            ax.set_ylabel(r"$\Delta V^2$")
            fr.save(fig, source)
        finally:
            plt.close(fig.fig)

    def text_elements(path):
        root = ElementTree.parse(path).getroot()
        return tuple(
            ElementTree.tostring(element)
            for element in root.findall(".//{http://www.w3.org/2000/svg}text")
        )

    # Act
    with mpl.rc_context({"svg.fonttype": "path"}):
        result = CliRunner().invoke(
            main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replayed)]
        )
        restored_fonttype = mpl.rcParams["svg.fonttype"]

    # Assert
    expected = text_elements(source)
    assert (
        result.exit_code,
        bool(expected),
        text_elements(replayed),
        restored_fonttype,
    ) == (0, True, expected, "path"), result.output


@pytest.mark.parametrize(
    ("extension", "original", "alternate", "font_marker", "alternate_marker"),
    [
        ("svg", "path", "none", rb'id="[^"]+-52"', rb"<text\b"),
        ("svg", "none", "path", rb"<text\b", rb'id="[^"]+-52"'),
        ("pdf", 3, 42, b"/Subtype /Type3", b"/Subtype /Type0"),
    ],
)
def test_reproduce_keeps_vector_font_encoding_when_default_changes(
    tmp_path, request, extension, original, alternate, font_marker, alternate_marker
):
    # Arrange
    import re

    import matplotlib as mpl
    from click.testing import CliRunner
    from matplotlib import pyplot as plt

    import figrecipe as fr
    from figrecipe._cli import main

    setting = f"{extension}.fonttype"
    source = tmp_path / f"source.{extension}"
    replayed = tmp_path / f"replayed.{extension}"
    alternate_export = tmp_path / f"alternate.{extension}"
    with mpl.rc_context({setting: original, "font.family": "DejaVu Sans"}):
        fig, ax = fr.subplots()
        request.addfinalizer(lambda: plt.close(fig.fig))
        ax.plot([0, 1], [0, 1])
        ax.set_xlabel("Recorded text")
        fr.save(fig, tmp_path / "source.png")
        fr.save(fig, source)

    # Act
    with mpl.rc_context({setting: alternate}):
        result = CliRunner().invoke(
            main,
            ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replayed)],
        )
        restored = mpl.rcParams[setting]
        fr.save(fig, alternate_export)

    # Assert
    assert (
        result.exit_code,
        bool(re.search(font_marker, source.read_bytes())),
        bool(re.search(font_marker, replayed.read_bytes())),
        bool(re.search(alternate_marker, replayed.read_bytes())),
        restored,
        bool(re.search(alternate_marker, alternate_export.read_bytes())),
    ) == (0, True, True, False, alternate, True), result.output


# EOF
