"""Check that figure commands offer the shared image formats in Bash."""

import pytest
from click.testing import CliRunner

from figrecipe._cli import main


@pytest.mark.parametrize("command", ["plot", "reproduce"])
def test_image_format_bash_completion(command):
    # Arrange
    env = {
        "_FIGRECIPE_COMPLETE": "bash_complete",
        "COMP_WORDS": f"figrecipe {command} --format ti",
        "COMP_CWORD": "3",
    }

    # Act
    result = CliRunner().invoke(main, prog_name="figrecipe", env=env)

    # Assert
    assert (result.exit_code, result.output.splitlines()) == (
        0,
        ["plain,tif", "plain,tiff"],
    ), result.output


@pytest.mark.parametrize("command", ["plot", "reproduce"])
@pytest.mark.parametrize(
    ("filename", "fmt", "expected_format"),
    [
        ("figure.jpg", "jpeg", "JPEG"),
        ("figure.jpeg", "jpg", "JPEG"),
        ("figure.tif", "tiff", "TIFF"),
        ("figure.tiff", "tif", "TIFF"),
    ],
)
def test_export_accepts_an_equivalent_format_and_filename_extension(
    tmp_path, command, filename, fmt, expected_format
):
    # Arrange
    spec = tmp_path / "spec.yml"
    spec.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n")
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    output = out_dir / filename
    runner = CliRunner()
    sources = {"plot": spec, "reproduce": _recorded_recipe(tmp_path)}

    # Act
    result = runner.invoke(
        main, [command, str(sources[command]), "-o", str(output), "--format", fmt]
    )

    # Assert
    assert (result.exit_code, _file_format(output)) == (
        0,
        expected_format,
    ), result.output


def _recorded_recipe(folder):
    import matplotlib.pyplot as plt

    import figrecipe as fr

    recipe = folder / "line.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [0, 2])
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)
    return recipe


def _file_format(path):
    from PIL import Image

    if not path.is_file():
        return None
    with Image.open(path) as exported:
        return exported.format
