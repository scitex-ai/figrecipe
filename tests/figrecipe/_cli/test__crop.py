"""Real-file controls for the crop CLI's margin parsing and input safety."""

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli._crop import crop


@pytest.mark.parametrize(
    "margin",
    ["badmm", "badpx", "mm", "px", "1.2px", "bad", "nanmm", "infmm", "-inf", "1e999"],
)
@pytest.mark.parametrize("options", [[], ["--overwrite"]])
def test_invalid_margin_reports_click_error_without_writing(tmp_path, margin, options):
    # Arrange
    source = tmp_path / "figure.png"
    Image.new("RGB", (20, 20), "white").save(source)
    original = source.read_bytes()
    arguments = [str(source), "--margin", margin, *options]
    # Act
    result = CliRunner().invoke(crop, arguments)
    # Assert
    assert {
        "exit": result.exit_code,
        "message": result.output,
        "raw_value_error": isinstance(result.exception, ValueError),
        "input": source.read_bytes(),
        "files": list(tmp_path.iterdir()),
    } == {
        "exit": 1,
        "message": f"Error: Invalid margin format: {margin}\n",
        "raw_value_error": False,
        "input": original,
        "files": [source],
    }


@pytest.mark.parametrize("margin,side", [("2px", 14), ("2mm", 58), ("0", 10)])
def test_valid_margin_crops_actual_pixels_and_preserves_input(tmp_path, margin, side):
    # Arrange
    source = tmp_path / "figure.png"
    image = Image.new("RGB", (20, 20), "white")
    image.paste((0, 0, 0), (5, 5, 15, 15))
    image.save(source, dpi=(300, 300))
    original = source.read_bytes()
    output = tmp_path / "figure_cropped.png"
    expected = Image.new("RGB", (side, side), "white")
    padding = (side - 10) // 2
    expected.paste((0, 0, 0), (padding, padding, padding + 10, padding + 10))
    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", margin])
    # Assert
    with Image.open(output) as actual:
        dimensions, pixels = actual.size, actual.tobytes()
    assert {
        "exit": result.exit_code,
        "message": result.output,
        "dimensions": dimensions,
        "pixels": pixels,
        "input": source.read_bytes(),
    } == {
        "exit": 0,
        "message": f"Cropped: {output}\n",
        "dimensions": expected.size,
        "pixels": expected.tobytes(),
        "input": original,
    }


@pytest.mark.parametrize(
    ("dpi", "margin", "expected"),
    [
        ((300, 600), "2mm", (58, 104)),
        ((114.8, 114.8), "1mm", (20, 20)),
        ((300, 600), "2px", (14, 14)),
    ],
)
def test_crop_preserves_physical_margins_and_resolution(
    tmp_path, dpi, margin, expected
):
    # Arrange
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source, dpi=dpi)
    with Image.open(source) as image:
        source_dpi = image.info["dpi"]
    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", margin])
    # Assert
    with Image.open(tmp_path / "figure_cropped.png") as image:
        assert (result.exit_code, image.size, image.info["dpi"]) == (
            0,
            expected,
            source_dpi,
        )


@pytest.mark.parametrize(
    ("save_options", "background_alpha", "foreground_alpha"),
    [
        ({}, 255, 255),
        ({"transparency": 0}, 0, 255),
        ({"transparency": b"\x00\x80"}, 0, 128),
    ],
)
def test_crop_indexed_png_uses_visible_colors(
    tmp_path, save_options, background_alpha, foreground_alpha
):
    # Arrange
    source = tmp_path / "indexed.png"
    with Image.new("P", (12, 12), 0) as image:
        image.putpalette([0, 0, 255, 255, 0, 0])
        image.paste(1, (0, 0, 4, 4))
        image.save(source, **save_options)
    with Image.new("RGBA", (8, 8), (0, 0, 255, background_alpha)) as expected:
        expected.paste((255, 0, 0, foreground_alpha), (2, 2, 6, 6))
        expected_pixels = expected.tobytes()
    original = source.read_bytes()
    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "2px"])
    # Assert
    with Image.open(tmp_path / "indexed_cropped.png") as image:
        assert (
            result.exit_code,
            image.mode,
            image.size,
            image.convert("RGBA").tobytes(),
            source.read_bytes(),
        ) == (0, "P", (8, 8), expected_pixels, original)


@pytest.mark.parametrize(
    ("mode", "background", "foreground", "distant_pixel", "height"),
    [
        ("LA", (220, 0), (220, 8), (220, 0), 4),
        ("LA", (220, 0), (30, 255), (0, 0), 4),
        ("LA", (220, 255), (30, 255), (220, 255), 4),
        ("LA", (220, 0), (220, 255), (220, 0), 12),
        ("RGBA", (30, 90, 200, 0), (30, 90, 200, 255), (30, 90, 200, 0), 12),
        ("RGBA", (30, 90, 200, 255), (220, 30, 10, 255), (30, 90, 200, 255), 4),
    ],
)
def test_crop_alpha_png(tmp_path, mode, background, foreground, distant_pixel, height):
    # Arrange
    source = tmp_path / "alpha.png"
    with Image.new(mode, (12, 12), background) as image:
        image.paste(foreground, (0, 0, 4, height))
        image.putpixel((10, 10), distant_pixel)
        image.save(source)
    with Image.new(mode, (8, height + 4), background) as expected:
        expected.paste(foreground, (2, 2, 6, height + 2))
        expected_pixels = expected.tobytes()
    original = source.read_bytes()
    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "2px"])
    # Assert
    with Image.open(tmp_path / "alpha_cropped.png") as image:
        assert (
            result.exit_code,
            image.mode,
            image.size,
            image.tobytes(),
            source.read_bytes(),
        ) == (0, mode, (8, height + 4), expected_pixels, original)


@pytest.fixture
def crop_input_alias(tmp_path, request):
    kind = request.param
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    original = source.read_bytes()
    output = source
    if kind == "hard link":
        output = tmp_path / "hard-link.png"
        output.hardlink_to(source)
    elif kind in {"symlink", "default symlink"}:
        output = tmp_path / "figure_cropped.png"
        output.symlink_to(source.name)
    options = [] if kind == "default symlink" else ["-o", str(output)]
    return source, original, options


@pytest.mark.parametrize(
    "crop_input_alias",
    ["same path", "symlink", "hard link", "default symlink"],
    indirect=True,
)
def test_crop_requires_overwrite_for_input_alias(crop_input_alias):
    # Arrange
    source, original, options = crop_input_alias

    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "0", *options])

    # Assert
    assert (
        result.exit_code,
        "would overwrite the input" in result.output,
        source.read_bytes(),
    ) == (1, True, original)


@pytest.mark.parametrize("explicit_output", [False, True])
def test_crop_can_overwrite_when_requested(tmp_path, explicit_output):
    # Arrange
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    options = ["-o", str(source)] if explicit_output else []

    # Act
    result = CliRunner().invoke(
        crop, [str(source), "--margin", "0", "--overwrite", *options]
    )
    with Image.open(source) as cropped:
        dimensions = cropped.size

    # Assert
    assert (result.exit_code, dimensions) == (0, (10, 10))


@pytest.mark.parametrize("directory_argument", ["image", "--output"])
def test_crop_rejects_directory_arguments(tmp_path, directory_argument):
    # Arrange
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    original = source.read_bytes()
    folder = tmp_path / "folder.png"
    folder.mkdir()
    arguments, parameter = {
        "image": ([str(folder)], "'IMAGE'"),
        "--output": ([str(source), "--output", str(folder)], "'-o' / '--output'"),
    }[directory_argument]

    # Act
    result = CliRunner().invoke(crop, arguments)

    # Assert
    assert (
        result.exit_code,
        f"Invalid value for {parameter}:" in result.output,
        f"File '{folder}' is a directory." in result.output,
        source.read_bytes(),
        list(folder.iterdir()),
    ) == (2, True, True, original, [])


@pytest.fixture
def unreadable_image(tmp_path, request):
    suffix = request.param
    source = tmp_path / f"figure{suffix}"
    if suffix == ".pdf":
        with Image.new("RGB", (20, 20), "white") as image:
            image.save(source)
    elif suffix == ".svg":
        source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"/>'
        )
    else:
        source.write_bytes(b"invalid PNG data")
    return source


@pytest.mark.parametrize("unreadable_image", [".pdf", ".svg", ".png"], indirect=True)
def test_crop_suggests_raster_formats_for_unreadable_input(tmp_path, unreadable_image):
    # Arrange
    source = unreadable_image
    original = source.read_bytes()

    # Act
    result = CliRunner().invoke(crop, [str(source)])

    # Assert
    assert (
        result.exit_code,
        str(source) in result.output,
        "Use a raster image such as PNG or JPEG." in result.output,
        source.read_bytes(),
        list(tmp_path.iterdir()),
    ) == (1, True, True, original, [source])


@pytest.fixture
def occupied_crop_destination(tmp_path, request):
    kind = request.param
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    original = source.read_bytes()
    output = tmp_path / "figure_cropped.png"
    target = tmp_path / "missing.png"
    existing_bytes = b"keep this existing output"
    if kind == "file":
        output.write_bytes(existing_bytes)
    elif kind == "directory":
        output.mkdir()
    else:
        output.symlink_to(target.name)
    return source, original, output


def _destination_state(path):
    if path.is_symlink():
        return "symlink", path.readlink(), path.exists()
    if path.is_dir():
        return "directory", list(path.iterdir())
    return "file", path.read_bytes()


@pytest.mark.parametrize(
    "occupied_crop_destination",
    ["file", "directory", "dangling symlink"],
    indirect=True,
)
def test_crop_requires_explicit_output_when_default_is_occupied(
    occupied_crop_destination,
):
    # Arrange
    source, original, output = occupied_crop_destination
    before = _destination_state(output)

    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "0"])

    # Assert
    assert (
        result.exit_code,
        result.output,
        source.read_bytes(),
        _destination_state(output),
    ) == (
        1,
        f"Error: Default output '{output}' already exists. Choose a path with --output.\n",
        original,
        before,
    )


def test_crop_replaces_existing_file_at_explicit_output(tmp_path):
    # Arrange
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    original = source.read_bytes()
    output = tmp_path / "figure_cropped.png"
    output.write_bytes(b"existing output")

    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "0", "-o", str(output)])

    # Assert
    with Image.open(output) as cropped:
        dimensions = cropped.size
    assert (result.exit_code, dimensions, source.read_bytes()) == (
        0,
        (10, 10),
        original,
    )


@pytest.mark.parametrize("name", ["trimmed", "trimmed.pgn"])
def test_crop_suggests_output_extension(tmp_path, name):
    # Arrange
    source = tmp_path / "figure.png"
    with Image.new("RGB", (20, 20), "white") as image:
        image.paste("black", (5, 5, 15, 15))
        image.save(source)
    original = source.read_bytes()
    output = tmp_path / name

    # Act
    result = CliRunner().invoke(crop, [str(source), "--output", str(output)])

    # Assert
    assert (
        result.exit_code,
        str(output) in result.output,
        "Use a filename ending in an image extension such as .png or .jpg."
        in result.output,
        source.read_bytes(),
        list(tmp_path.iterdir()),
    ) == (1, True, True, original, [source])
