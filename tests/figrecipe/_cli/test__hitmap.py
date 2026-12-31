"""Real image hitmaps preserve JSON statistics and write readable outputs."""

import json

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.fixture
def images(tmp_path):
    # Arrange
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    image = Image.new("RGB", (10, 10), "white")
    image.save(original)
    image.putpixel((0, 0), (0, 0, 0))
    # Act
    image.save(reproduced)
    # Assert: fixture data is deliberately one changed pixel.
    return original, reproduced


@pytest.mark.parametrize("mode", ["diff", "binary", "heatmap"])
@pytest.mark.parametrize("position", ["root", "local", "both"])
def test_hitmap_json_writes_actual_image(images, tmp_path, mode, position):
    # Arrange
    original, reproduced = images
    output = tmp_path / "hitmap.png"
    args = ["show-hitmap", str(original), str(reproduced), "-o", str(output),
            "--mode", mode, "--no-bbox"]
    variants = {"root": ["--json", *args], "local": [*args, "--json"],
                "both": ["--json", *args, "--json"]}
    # Act
    result = CliRunner().invoke(main, variants[position])
    data = json.loads(result.stdout)
    with Image.open(output) as rendered:
        size = rendered.size
    # Assert
    assert (result.exit_code, data["output"], data["mode"],
            data["stats"]["mismatch_pixels"], data["stats"]["mse"], size) == (
                0, str(output), mode, 1, 650.25, (10, 10),
            )


def test_hitmap_text_remains_available(images, tmp_path):
    # Arrange
    original, reproduced = images
    args = ["show-hitmap", str(original), str(reproduced), "-o", str(tmp_path / "text.png")]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, "Hitmap saved:" in result.stdout) == (0, True)


def test_hitmap_missing_input_is_usage_error(tmp_path):
    # Arrange
    missing = str(tmp_path / "missing.png")
    # Act
    result = CliRunner().invoke(main, ["--json", "show-hitmap", missing, missing])
    # Assert
    assert result.exit_code == 2


@pytest.mark.parametrize(
    "alias",
    ["original", "reproduced", "hard link", "symlink", "default", "default symlink"],
)
def test_hitmap_keeps_inputs_when_output_aliases_either_image(images, alias):
    # Arrange
    original, reproduced = images
    original_bytes = original.read_bytes()
    reproduced_bytes = reproduced.read_bytes()
    output = original.with_stem(f"{original.stem}_hitmap")
    if alias == "original":
        output = original
    elif alias == "reproduced":
        output = reproduced
    elif alias == "hard link":
        output.hardlink_to(original)
    elif alias in {"symlink", "default symlink"}:
        output.symlink_to(reproduced.name)
    else:
        reproduced.rename(output)
        reproduced = output
    args = ["show-hitmap", str(original), str(reproduced), "--no-bbox"]
    if alias not in {"default", "default symlink"}:
        args.extend(["--output", str(output)])

    # Act
    result = CliRunner().invoke(main, args)

    # Assert
    assert (
        result.exit_code,
        "would overwrite an input image" in result.output,
        "Choose a different --output." in result.output,
        original.read_bytes(),
        reproduced.read_bytes(),
    ) == (1, True, True, original_bytes, reproduced_bytes)


@pytest.mark.parametrize("explicit_output", [False, True])
def test_hitmap_writes_an_independent_output(images, explicit_output):
    # Arrange
    original, reproduced = images
    original_bytes = original.read_bytes()
    reproduced_bytes = reproduced.read_bytes()
    output = original.with_stem(f"{original.stem}_hitmap")
    args = ["show-hitmap", str(original), str(reproduced), "--mode", "binary", "--no-bbox"]
    if explicit_output:
        output.write_bytes(b"previous hitmap")
        args.extend(["--output", str(output)])

    # Act
    result = CliRunner().invoke(main, args)
    with Image.open(output) as rendered:
        size = rendered.size
        different = rendered.getpixel((0, 0))
        matching = rendered.getpixel((1, 1))

    # Assert
    assert (
        result.exit_code,
        size,
        different,
        matching,
        original.read_bytes(),
        reproduced.read_bytes(),
    ) == (0, (10, 10), (255, 0, 0), (0, 200, 0), original_bytes, reproduced_bytes)


@pytest.mark.parametrize("kind", ["file", "directory", "symlink", "dangling symlink"])
def test_hitmap_preserves_existing_default_destination(images, kind):
    # Arrange
    original, reproduced = images
    output = original.with_stem(f"{original.stem}_hitmap")
    target = output.with_name("other.png")
    previous = b"previous file"
    if kind == "file":
        output.write_bytes(previous)
    elif kind == "directory":
        output.mkdir()
    else:
        if kind == "symlink":
            target.write_bytes(previous)
        output.symlink_to(target.name)

    # Act
    result = CliRunner().invoke(
        main, ["show-hitmap", str(original), str(reproduced), "--no-bbox"]
    )

    if kind == "file":
        preserved = output.read_bytes() == previous
    elif kind == "directory":
        preserved = output.is_dir() and not list(output.iterdir())
    else:
        expected_target = previous if kind == "symlink" else None
        target_content = target.read_bytes() if target.exists() else None
        preserved = output.readlink().name == target.name and target_content == expected_target

    # Assert
    assert (result.exit_code, result.output, preserved) == (
        1,
        f"Error: Default output '{output}' already exists. Choose a path with --output.\n",
        True,
    )
