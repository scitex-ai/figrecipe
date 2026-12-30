"""Smoke import mirror for figrecipe._cli._convert.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__cli__convert_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._convert"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(("dpi", "options"), [("0", ["--dry-run"]), ("-10", [])])
def test_convert_rejects_non_positive_dpi(tmp_path, dpi, options):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    Image.new("RGB", (8, 8)).save(source)
    output = tmp_path / "converted.pdf"

    # Act
    result = CliRunner().invoke(
        main,
        [
            "convert",
            str(source),
            "-f",
            "pdf",
            "-o",
            str(output),
            "--dpi",
            dpi,
            *options,
        ],
    )

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--dpi'" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


@pytest.mark.parametrize(
    ("source_ext", "target", "expected_exit", "message"),
    [
        ("png", "svg", 1, "Cannot convert raster image to SVG"),
        ("png", "yaml", 1, "Cannot convert image to YAML"),
        ("pdf", "png", 1, "Unsupported source format"),
        ("png", "pdf", 0, "DRY RUN"),
    ],
)
def test_convert_dry_run_checks_the_format_pair(
    tmp_path, source_ext, target, expected_exit, message
):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / f"source.{source_ext}"
    Image.new("RGB", (8, 8)).save(source)
    output = tmp_path / f"output.{target}"

    # Act
    result = CliRunner().invoke(
        main,
        ["convert", str(source), "-f", target, "-o", str(output), "--dry-run"],
    )

    # Assert
    assert (result.exit_code, message in result.output, output.exists()) == (
        expected_exit,
        True,
        False,
    ), result.output


def test_convert_exports_an_image_without_rewriting_the_recipe(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    fig, ax = fr.subplots()
    ax.plot([1, 2], [3, 4], id="line")
    fig.save_recipe(source)
    source.write_bytes(b"# Authored recipe\n" + source.read_bytes())
    before = source.read_bytes()

    # Act
    try:
        result = CliRunner().invoke(main, ["convert", str(source), "-f", "png"])
        original_still_open = plt.fignum_exists(fig.fig.number)
    finally:
        plt.close(fig.fig)

    # Assert
    assert (
        result.exit_code,
        (tmp_path / "source.png").is_file(),
        source.read_bytes(),
        original_still_open,
    ) == (0, True, before, True), result.output


def test_convert_rejects_an_incomplete_recipe_replay(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    output = tmp_path / "source.png"
    fig, ax = fr.subplots()
    ax.plot([1, 2], [3, 4], id="line")
    try:
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    recipe = source.read_text(encoding="utf-8")
    changed = recipe.replace("function: plot", "function: unavailable_plot_tool", 1)
    source.write_text(changed, encoding="utf-8")

    # Act
    result = CliRunner().invoke(main, ["convert", str(source), "-f", "png"])

    # Assert
    assert (
        result.exit_code,
        "Replay was incomplete" in result.output,
        "unavailable_plot_tool" in result.output,
        output.exists(),
    ) == (1, True, True, False), result.output


@pytest.mark.parametrize("options", [[], ["--dry-run"]])
def test_convert_refuses_to_replace_its_input(tmp_path, options):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image, PngImagePlugin

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Description", "Source image")
    Image.new("RGB", (8, 8)).save(source, pnginfo=metadata)
    before = source.read_bytes()

    # Act
    result = CliRunner().invoke(main, ["convert", str(source), "-f", "png", *options])

    # Assert
    assert (
        result.exit_code,
        "overwrite the input" in result.output,
        source.read_bytes(),
    ) == (2, True, before), result.output


@pytest.mark.parametrize(
    ("name", "options", "expected_exit", "message", "expect_pdf"),
    [
        ("output", [], 0, "Converted:", True),
        ("output", ["--dry-run"], 0, "DRY RUN", False),
        ("output.png", [], 2, "does not match --format", False),
        ("output.png", ["--dry-run"], 2, "does not match --format", False),
    ],
)
def test_convert_output_extension_matches_format(
    tmp_path, name, options, expected_exit, message, expect_pdf
):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    Image.new("RGB", (8, 8)).save(source)
    output = tmp_path / name
    pdf = tmp_path / "output.pdf"

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "pdf", "-o", str(output), *options]
    )

    # Assert
    wrote_pdf = pdf.is_file() and pdf.read_bytes().startswith(b"%PDF")
    assert (
        result.exit_code,
        message in result.output,
        str(pdf) in result.output,
        wrote_pdf,
        output.exists(),
    ) == (expected_exit, True, expected_exit == 0, expect_pdf, False), result.output


@pytest.mark.parametrize("separate_folder", [False, True])
def test_convert_yaml_can_replay_from_its_destination(tmp_path, separate_folder):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    figure, axes = fr.subplots()
    axes.plot([1, 2, 3], [2, 5, 7], id="line")
    try:
        figure.save_recipe(source)
    finally:
        plt.close(figure.fig)
    source.write_bytes(b"# Original recipe\n" + source.read_bytes())
    original = source.read_bytes()
    folder = tmp_path / "export" if separate_folder else tmp_path
    folder.mkdir(exist_ok=True)
    target = folder / "copied.yml"

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "--format", "yaml", "--output", str(target)]
    )
    values = None
    if result.exit_code == 0:
        replayed, ax = fr.reproduce(target)
        try:
            values = list(ax.lines[0].get_ydata())
        finally:
            plt.close(replayed.fig)

    # Assert
    assert (
        result.exit_code,
        values,
        source.read_bytes() == original,
        separate_folder or target.read_bytes() == original,
    ) == (0, [2, 5, 7], True, True), result.output
