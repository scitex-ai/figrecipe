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


@pytest.mark.parametrize("kind", ["same path", "symlink", "hard link", "default symlink"])
def test_crop_requires_overwrite_for_input_alias(tmp_path, kind):
    # Arrange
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
    if directory_argument == "image":
        arguments = [str(folder)]
        parameter = "'IMAGE'"
    else:
        arguments = [str(source), "--output", str(folder)]
        parameter = "'-o' / '--output'"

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


@pytest.mark.parametrize("suffix", [".pdf", ".svg", ".png"])
def test_crop_suggests_raster_formats_for_unreadable_input(tmp_path, suffix):
    # Arrange
    source = tmp_path / f"figure{suffix}"
    if suffix == ".pdf":
        with Image.new("RGB", (20, 20), "white") as image:
            image.save(source)
    elif suffix == ".svg":
        source.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"/>')
    else:
        source.write_bytes(b"invalid PNG data")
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


@pytest.mark.parametrize("kind", ["file", "directory", "dangling symlink"])
def test_crop_requires_explicit_output_when_default_is_occupied(tmp_path, kind):
    # Arrange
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

    # Act
    result = CliRunner().invoke(crop, [str(source), "--margin", "0"])

    # Assert
    assert (result.exit_code, result.output, source.read_bytes()) == (
        1,
        f"Error: Default output '{output}' already exists. Choose a path with --output.\n",
        original,
    )
    if kind == "file":
        assert output.read_bytes() == existing_bytes
    elif kind == "directory":
        assert output.is_dir() and not list(output.iterdir())
    else:
        assert output.readlink().name == target.name and not target.exists()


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
    assert (result.exit_code, dimensions, source.read_bytes()) == (0, (10, 10), original)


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
        "Use a filename ending in an image extension such as .png or .jpg." in result.output,
        source.read_bytes(),
        list(tmp_path.iterdir()),
    ) == (1, True, True, original, [source])
