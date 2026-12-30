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
