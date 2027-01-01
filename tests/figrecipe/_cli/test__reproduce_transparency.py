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


@pytest.fixture
def png_at_144_dpi(tmp_path):
    figure, axes = fr.subplots()
    try:
        axes.plot([0, 1, 2], [0, 1, 4])
        image = tmp_path / "measured.png"
        fr.save(figure, image, dpi=144)
    finally:
        plt.close(figure.fig)
    return image


def test_reproduce_uses_the_recorded_export_dpi(png_at_144_dpi):
    # Arrange
    output = png_at_144_dpi.with_name("replay.png")

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(png_at_144_dpi.with_suffix(".yaml")), "-o", str(output)]
    )

    # Assert
    with Image.open(png_at_144_dpi) as original, Image.open(output) as replay:
        assert (result.exit_code, replay.size, replay.tobytes()) == (
            0,
            original.size,
            original.tobytes(),
        ), result.output


def test_reproduce_explicit_dpi_overrides_the_recorded_export(png_at_144_dpi):
    # Arrange
    output = png_at_144_dpi.with_name("replay.png")

    # Act
    result = CliRunner().invoke(
        main,
        [
            "reproduce",
            str(png_at_144_dpi.with_suffix(".yaml")),
            "-o",
            str(output),
            "--dpi",
            "192",
        ],
    )

    # Assert
    with Image.open(output) as replay:
        assert (result.exit_code, round(replay.info["dpi"][0])) == (0, 192), (
            result.output
        )


def test_resaving_a_reproduced_png_uses_its_export_dpi(png_at_144_dpi):
    # Arrange
    output = png_at_144_dpi.with_name("replay.png")
    figure, _ = fr.reproduce(png_at_144_dpi.with_suffix(".yaml"))

    # Act
    try:
        fr.save(figure, output)
    finally:
        plt.close(figure.fig)

    # Assert
    with Image.open(png_at_144_dpi) as original, Image.open(output) as replay:
        assert (replay.size, replay.tobytes()) == (original.size, original.tobytes())


def test_reproduce_legacy_recipe_without_export_dpi_defaults_to_300(tmp_path):
    # Arrange
    source = tmp_path / "legacy.yaml"
    output = tmp_path / "replay.png"
    figure, axes = fr.subplots(dpi=96)
    try:
        axes.plot([0, 1, 2], [0, 1, 4])
        figure.save_recipe(source)
    finally:
        plt.close(figure.fig)

    # Act
    result = CliRunner().invoke(main, ["reproduce", str(source), "-o", str(output)])

    # Assert
    with Image.open(output) as replay:
        assert (result.exit_code, round(replay.info["dpi"][0])) == (0, 300), (
            result.output
        )


@pytest.mark.parametrize(
    ("arguments", "expected_output"),
    [([], False), (["--output", "{output}"], True)],
    ids=["preview-only", "preview-and-export"],
)
def test_reproduce_show_honors_an_explicit_output(
    png_at_144_dpi, arguments, expected_output
):
    # Arrange
    output = png_at_144_dpi.with_name("replay.png")
    options = [argument.format(output=output) for argument in arguments]
    default_output = png_at_144_dpi.with_suffix(".reproduced.png")

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(png_at_144_dpi), "--show", *options]
    )

    # Assert
    assert (result.exit_code, output.exists(), default_output.exists()) == (
        0,
        expected_output,
        False,
    ), result.output


def test_reproduce_show_refuses_to_overwrite_its_source(png_at_144_dpi):
    # Arrange
    before = png_at_144_dpi.read_bytes()

    # Act
    result = CliRunner().invoke(
        main,
        ["reproduce", str(png_at_144_dpi), "--show", "--output", str(png_at_144_dpi)],
    )

    # Assert
    assert (result.exit_code, png_at_144_dpi.read_bytes()) == (2, before), result.output
