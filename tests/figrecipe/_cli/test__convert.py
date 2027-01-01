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


@pytest.mark.parametrize("fmt, signature", [("png", b"\x89PNG"), ("pdf", b"%PDF")])
def test_convert_png_creates_requested_output_folder(tmp_path, fmt, signature):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    Image.new("RGB", (8, 8), "blue").save(source)
    before = source.read_bytes()
    output = tmp_path / "paper" / "figures" / f"figure.{fmt}"

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", fmt, "-o", str(output)]
    )

    # Assert
    assert (
        result.exit_code,
        output.is_file() and output.read_bytes().startswith(signature),
        source.read_bytes(),
    ) == (0, True, before), result.output


@pytest.mark.parametrize("options, dpi", [([], 300), (["--dpi", "144"], 144)])
def test_convert_png_writes_dpi_without_resampling(tmp_path, options, dpi):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    output = tmp_path / "output.png"
    image = Image.new("RGBA", (9, 7), (20, 30, 40, 128))
    pixels = image.tobytes()
    image.save(source, dpi=(96, 96))

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "png", "-o", str(output), *options]
    )
    with Image.open(output) as converted:
        actual = (
            result.exit_code,
            converted.size,
            converted.tobytes(),
            converted.info.get("dpi"),
        )

    # Assert
    assert actual == (0, (9, 7), pixels, pytest.approx((dpi, dpi), abs=0.02)), (
        result.output
    )


@pytest.mark.parametrize(
    "options, status, message, signature",
    [
        ([], 2, "already exists", b"existing PDF"),
        (["--dry-run"], 2, "already exists", b"existing PDF"),
        (["--yes"], 0, "Converted:", b"%PDF"),
        (["--output", "{output}"], 0, "Converted:", b"%PDF"),
    ],
)
def test_convert_requires_explicit_replacement_of_default_output(
    tmp_path, options, status, message, signature
):
    # Arrange
    from click.testing import CliRunner
    from PIL import Image

    from figrecipe._cli import main

    source = tmp_path / "source.png"
    Image.new("RGB", (8, 8)).save(source)
    output = source.with_suffix(".pdf")
    output.write_bytes(b"existing PDF")
    output_options = [option.format(output=output) for option in options]

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "pdf", *output_options]
    )

    # Assert
    assert (
        result.exit_code,
        message in result.output,
        output.read_bytes().startswith(signature),
    ) == (status, True, True), result.output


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


@pytest.mark.parametrize("options", [[], ["--dry-run"], ["--yes"]])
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


@pytest.mark.parametrize("csv_format", ["separate", "single"])
def test_recipe_image_conversion_preserves_referenced_csv(tmp_path, csv_format):
    # Arrange
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [1, 0, 3], id="line")
    fig.save_recipe(source, csv_format=csv_format)
    csv_path = next(tmp_path.rglob("*.csv"))
    before = csv_path.read_bytes()
    alias = tmp_path / "output.png"
    alias.hardlink_to(csv_path)

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "png", "-o", str(alias)]
    )

    # Assert
    assert (
        result.exit_code,
        "overwrite the input" in result.output,
        csv_path.read_bytes(),
        alias.samefile(csv_path),
    ) == (2, True, before, True), result.output


@pytest.mark.parametrize(
    ("separate_folder", "csv_format"),
    [(False, "separate"), (True, "separate"), (True, "single")],
)
def test_convert_yaml_can_replay_from_its_destination(
    tmp_path, separate_folder, csv_format
):
    # Arrange
    import json

    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    figure, axes = fr.subplots()
    axes.plot([1, 2, 3], [2, 5, 7], id="line")
    try:
        figure.save_recipe(source, csv_format=csv_format)
    finally:
        plt.close(figure.fig)
    source.write_bytes(b"# Original recipe\n" + source.read_bytes())
    original = source.read_bytes()
    overrides = source.with_suffix(".overrides.json")
    edits = json.dumps({"call_overrides": {"line": {"color": "magenta"}}})
    overrides.write_text(edits, encoding="utf-8")
    folder = tmp_path / "export" if separate_folder else tmp_path
    folder.mkdir(exist_ok=True)
    target = folder / "copied.yml"

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "--format", "yaml", "--output", str(target)]
    )
    replayed, ax = fr.reproduce(target)
    try:
        values = list(ax.lines[0].get_ydata())
        color = ax.lines[0].get_color()
    finally:
        plt.close(replayed.fig)

    # Assert
    assert (
        result.exit_code,
        values,
        color,
        source.read_bytes() == original,
        overrides.read_text(encoding="utf-8") == edits,
        separate_folder or target.read_bytes() == original,
    ) == (0, [2, 5, 7], "magenta", True, True, True), result.output


def test_convert_yaml_refuses_to_inherit_unrelated_editor_overrides(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    fig, ax = fr.subplots()
    ax.plot([1, 2], [2, 3], id="line")
    try:
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    target = tmp_path / "output.yml"
    overrides = target.with_suffix(".overrides.json")
    stale = '{"call_overrides": {"line": {"color": "yellow"}}}'
    overrides.write_text(stale, encoding="utf-8")

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "yaml", "-o", str(target)]
    )

    # Assert
    assert (
        result.exit_code,
        "existing editor overrides" in result.output,
        target.exists(),
        overrides.read_text(encoding="utf-8"),
    ) == (2, True, False, stale), result.output


def test_convert_yaml_preserves_destination_when_override_path_is_a_directory(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    fig, ax = fr.subplots()
    ax.plot([1, 2], [2, 3], id="line")
    try:
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    source.with_suffix(".overrides.json").write_text("{}", encoding="utf-8")
    target = tmp_path / "output.yml"
    target.write_bytes(b"# Existing recipe\n")
    target.with_suffix(".overrides.json").mkdir()

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "yaml", "-o", str(target)]
    )

    # Assert
    assert (
        result.exit_code,
        "editor overrides path is a directory" in result.output,
        target.read_bytes(),
    ) == (2, True, b"# Existing recipe\n"), result.output


@pytest.mark.parametrize("name", ["copied", "copied.yml"])
def test_convert_yaml_rejects_directory_destination_before_writing(tmp_path, name):
    # Arrange
    import matplotlib.pyplot as plt
    from click.testing import CliRunner

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.yaml"
    figure, axes = fr.subplots()
    axes.plot(range(100), range(100), id="line")
    try:
        figure.save_recipe(source)
    finally:
        plt.close(figure.fig)
    target = tmp_path / "export" / name
    target.mkdir(parents=True)

    # Act
    result = CliRunner().invoke(
        main, ["convert", str(source), "-f", "yaml", "-o", str(target)]
    )

    # Assert
    assert (
        result.exit_code,
        "is a directory" in result.output,
        set(target.parent.iterdir()),
    ) == (2, True, {target}), result.output
