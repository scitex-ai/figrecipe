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
