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
    args = [
        "show-hitmap",
        str(original),
        str(reproduced),
        "-o",
        str(output),
        "--mode",
        mode,
        "--no-bbox",
    ]
    variants = {
        "root": ["--json", *args],
        "local": [*args, "--json"],
        "both": ["--json", *args, "--json"],
    }
    # Act
    result = CliRunner().invoke(main, variants[position])
    data = json.loads(result.stdout)
    size_fields = {"original_size", "reproduced_size", "compared_size"}
    with Image.open(output) as rendered:
        size = rendered.size
    # Assert
    assert (
        result.exit_code,
        data["output"],
        data["mode"],
        data["stats"]["mismatch_pixels"],
        data["stats"]["mse"],
        size,
        size_fields.isdisjoint(data["stats"]),
    ) == (
        0,
        str(output),
        mode,
        1,
        650.25,
        (10, 10),
        True,
    )


def test_hitmap_text_remains_available(images, tmp_path):
    # Arrange
    original, reproduced = images
    args = [
        "show-hitmap",
        str(original),
        str(reproduced),
        "-o",
        str(tmp_path / "text.png"),
    ]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, "Hitmap saved:" in result.stdout) == (0, True)


@pytest.fixture
def different_size_hitmap_args(tmp_path):
    original = tmp_path / "original.png"
    reproduced = tmp_path / "reproduced.png"
    Image.new("RGB", (12, 9), "white").save(original)
    Image.new("RGB", (10, 11), "white").save(reproduced)
    return ["show-hitmap", str(original), str(reproduced), "--no-bbox"]


def test_hitmap_text_warns_when_only_overlap_matches(different_size_hitmap_args):
    # Arrange
    runner = CliRunner()
    # Act
    result = runner.invoke(main, different_size_hitmap_args)
    # Assert
    assert (
        result.exit_code,
        "original 12 × 9" in result.stdout,
        "reproduced 10 × 11" in result.stdout,
        "compared only the 10 × 9 overlap" in result.stdout,
    ) == (0, True, True, True)


def test_hitmap_json_reports_overlap_dimensions(different_size_hitmap_args):
    # Arrange
    args = [*different_size_hitmap_args, "--json"]
    # Act
    result = CliRunner().invoke(main, args)
    stats = json.loads(result.stdout)["stats"]
    # Assert
    assert (
        result.exit_code,
        stats.get("original_size"),
        stats.get("reproduced_size"),
        stats.get("compared_size"),
        stats["total_pixels"],
        stats["match_pixels"],
    ) == (0, [12, 9], [10, 11], [10, 9], 90, 90)


def test_hitmap_missing_input_is_usage_error(tmp_path):
    # Arrange
    missing = str(tmp_path / "missing.png")
    # Act
    result = CliRunner().invoke(main, ["--json", "show-hitmap", missing, missing])
    # Assert
    assert result.exit_code == 2


@pytest.fixture
def hitmap_input_alias(images, request):
    alias = request.param
    original, reproduced = images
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
    return original, reproduced, args


@pytest.mark.parametrize(
    "hitmap_input_alias",
    ["original", "reproduced", "hard link", "symlink", "default", "default symlink"],
    indirect=True,
)
def test_hitmap_keeps_inputs_when_output_aliases_either_image(hitmap_input_alias):
    # Arrange
    original, reproduced, args = hitmap_input_alias
    original_bytes = original.read_bytes()
    reproduced_bytes = reproduced.read_bytes()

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


@pytest.fixture
def hitmap_output(images, request):
    original, _ = images
    output = original.with_stem(f"{original.stem}_hitmap")
    options = []
    if request.param == "explicit":
        output.write_bytes(b"previous hitmap")
        options = ["--output", str(output)]
    return output, options


@pytest.mark.parametrize("hitmap_output", ["default", "explicit"], indirect=True)
def test_hitmap_writes_an_independent_output(images, hitmap_output):
    # Arrange
    original, reproduced = images
    original_bytes = original.read_bytes()
    reproduced_bytes = reproduced.read_bytes()
    output, options = hitmap_output
    args = [
        "show-hitmap",
        str(original),
        str(reproduced),
        "--mode",
        "binary",
        "--no-bbox",
        *options,
    ]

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


@pytest.fixture
def occupied_hitmap_destination(images, request):
    kind = request.param
    original, _ = images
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
    return output


def _destination_state(path):
    if path.is_symlink():
        target = path.parent / path.readlink()
        return (
            "symlink",
            path.readlink(),
            target.read_bytes() if target.exists() else None,
        )
    if path.is_dir():
        return "directory", list(path.iterdir())
    return "file", path.read_bytes()


@pytest.mark.parametrize(
    "occupied_hitmap_destination",
    ["file", "directory", "symlink", "dangling symlink"],
    indirect=True,
)
def test_hitmap_preserves_existing_default_destination(
    images, occupied_hitmap_destination
):
    # Arrange
    original, reproduced = images
    output = occupied_hitmap_destination
    before = _destination_state(output)

    # Act
    result = CliRunner().invoke(
        main, ["show-hitmap", str(original), str(reproduced), "--no-bbox"]
    )

    # Assert
    assert (result.exit_code, result.output, _destination_state(output)) == (
        1,
        f"Error: Default output '{output}' already exists. Choose a path with --output.\n",
        before,
    )
