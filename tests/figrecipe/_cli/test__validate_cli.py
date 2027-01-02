"""Input checks for the public validate command."""

import json
from zipfile import ZipFile

import pytest
from click.testing import CliRunner
from PIL import Image

from figrecipe._cli import main


@pytest.fixture
def recipe(tmp_path):
    path = tmp_path / "figure.yaml"
    path.write_text("figrecipe: '1.0'\naxes: {ax_0_0: {}}\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "options",
    [
        ["--threshold", "-1"],
        ["--threshold", "nan", "--quiet"],
        ["--threshold", "inf"],
        ["--threshold", "-inf", "--strict"],
    ],
)
def test_validate_rejects_invalid_mse_threshold(recipe, options):
    # Arrange
    runner = CliRunner()

    # Act
    result = runner.invoke(main, ["validate", str(recipe), *options])

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--threshold'" in result.output,
        "finite, non-negative MSE threshold" in " ".join(result.output.split()),
    ) == (2, True, True)


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        (["--threshold", "0", "--quiet"], "PASS"),
        (["--threshold", "0.25"], "Threshold: 0.25"),
        (["--threshold", "0.25", "--strict"], "Threshold: 0.0"),
    ],
)
def test_validate_accepts_usable_mse_thresholds(recipe, options, expected):
    # Arrange
    runner = CliRunner()

    # Act
    result = runner.invoke(main, ["validate", str(recipe), *options])

    # Assert
    assert (result.exit_code, expected in result.stdout) == (0, True)


@pytest.mark.parametrize(
    "options", [["--json", "validate"], ["validate", "--json", "--quiet"]]
)
def test_validate_emits_json_with_the_effective_threshold(recipe, options):
    # Arrange
    args = [*options, str(recipe), "--threshold", "0.25", "--strict"]
    # Act
    result = CliRunner().invoke(main, args)
    # Assert
    assert (result.exit_code, json.loads(result.stdout)) == (
        0,
        {
            "valid": True,
            "mse": 0.0,
            "threshold": 0.0,
            "message": "Recipe produces consistent output",
            "replay_warnings": [],
        },
    )


def test_validate_emits_json_for_incomplete_replay(recipe):
    # Arrange
    recipe.write_text(
        """
figrecipe: '1.0'
axes:
  ax_0_0:
    calls:
      - {id: line, function: unavailable_plot_tool, args: [], kwargs: {}}
""",
        encoding="utf-8",
    )
    # Act
    result = CliRunner().invoke(main, ["validate", "--json", str(recipe)])
    # Assert
    report = json.loads(result.stdout)
    assert (
        result.exit_code,
        report["valid"],
        report["mse"],
        "Replay was incomplete" in report["message"],
        "unavailable_plot_tool" in " ".join(report["replay_warnings"]),
    ) == (1, False, 0.0, True, True)


def test_validate_names_recipe_with_yaml_syntax_error(tmp_path):
    # Arrange
    recipe = tmp_path / "broken.yaml"
    recipe.write_text("axes: [", encoding="utf-8")

    # Act
    result = CliRunner().invoke(main, ["validate", str(recipe)])

    # Assert
    assert (
        result.exit_code,
        recipe.name in result.output,
        "line 1" in result.output,
    ) == (
        1,
        True,
        True,
    )


@pytest.fixture
def bundle_inputs(recipe, tmp_path):
    directory = tmp_path / "figure"
    directory.mkdir()
    bundled_recipe = directory / "recipe.yaml"
    bundled_recipe.write_bytes(recipe.read_bytes())
    archive = tmp_path / "figure.zip"
    with ZipFile(archive, "w") as bundle:
        bundle.write(bundled_recipe, "figure/recipe.yaml")
    alternate = tmp_path / "alternate.yml"
    alternate.write_bytes(recipe.read_bytes())
    image = tmp_path / "alternate.png"
    Image.new("RGB", (2, 2)).save(image)
    return {
        "yaml": recipe,
        "yml": alternate,
        "zip": archive,
        "unpacked": directory,
        "image": image,
    }


@pytest.mark.parametrize("kind", ["yaml", "yml", "zip", "unpacked", "image"])
def test_validate_accepts_documented_recipe_inputs(bundle_inputs, kind):
    # Arrange
    args = ["validate", str(bundle_inputs[kind]), "--strict", "--quiet"]

    # Act
    result = CliRunner().invoke(main, args)

    # Assert
    assert (result.exit_code, result.stdout.strip()) == (0, "PASS")


def test_validate_uses_yml_file_when_image_yaml_companion_is_a_directory(recipe):
    # Arrange
    alternate = recipe.with_suffix(".yml")
    recipe.rename(alternate)
    recipe.mkdir()
    image = recipe.with_suffix(".png")
    Image.new("RGB", (2, 2)).save(image)

    # Act
    result = CliRunner().invoke(main, ["validate", str(image), "--strict", "--quiet"])

    # Assert
    assert (result.exit_code, result.stdout.strip()) == (0, "PASS"), result.output


def test_validate_ignores_yaml_named_subdirectories_in_an_unpacked_bundle(recipe):
    # Arrange
    directory = recipe.parent / "unpacked"
    directory.mkdir()
    (directory / "recipe.yaml").mkdir()
    (directory / "assets.yml").mkdir()
    (directory / "figure.yml").write_bytes(recipe.read_bytes())

    # Act
    result = CliRunner().invoke(
        main, ["validate", str(directory), "--strict", "--quiet"]
    )

    # Assert
    assert (result.exit_code, result.stdout.strip()) == (0, "PASS"), result.output


def test_validate_help_lists_supported_recipe_inputs():
    # Arrange
    runner = CliRunner()

    # Act
    result = runner.invoke(main, ["validate", "--help"])
    help_text = " ".join(result.stdout.split())

    # Assert
    assert (
        result.exit_code,
        ".yaml or .yml recipe file" in help_text,
        ".zip bundle containing a YAML recipe or replayable spec.json" in help_text,
        "unpacked bundle directory containing a recipe" in help_text,
        "figure.png and figure.yaml" in help_text,
    ) == (0, True, True, True, True)
