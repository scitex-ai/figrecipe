"""PNG replay preserves the original save's alpha channel."""

import pytest
from click.testing import CliRunner
from matplotlib import pyplot as plt
from PIL import Image

import figrecipe as fr
from figrecipe._cli import main


@pytest.mark.parametrize("transparent", [True, False])
def test_reproduce_keeps_png_transparency_from_save_time(tmp_path, transparent):
    # Arrange
    source = tmp_path / "source.png"
    output = tmp_path / "replayed.png"
    alternate = tmp_path / "alternate.png"
    style = fr.load_style("SCITEX")
    previous = style.output.transparent
    style.output.transparent = not transparent
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1, 2], [1, 0, 2])
        style.output.transparent = transparent
        fr.save(fig, source, facecolor="none")
        style.output.transparent = not transparent

        # Act
        result = CliRunner().invoke(
            main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(output)]
        )
        fr.save(fig, alternate, facecolor="none")
    finally:
        plt.close(fig.fig)
        style.output.transparent = previous

    # Assert
    with (
        Image.open(source) as original,
        Image.open(output) as replayed,
        Image.open(alternate) as differently_saved,
    ):
        assert (
            result.exit_code,
            replayed.size,
            replayed.tobytes() == original.tobytes(),
            differently_saved.tobytes() != original.tobytes(),
        ) == (0, original.size, True, True), result.output
