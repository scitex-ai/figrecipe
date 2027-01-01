"""Smoke import mirror for figrecipe._cli._info.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import os

import pytest


@pytest.fixture
def copied_recipe(tmp_path):
    import matplotlib.pyplot as plt

    import figrecipe as fr

    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1, 2], [2, 5, 3], id="trace")
        fr.save(fig, recipe, validate=False, verbose=False)
    finally:
        plt.close(fig.fig)

    received = tmp_path / "received"
    received.mkdir()
    copy = received / recipe.name
    copy.write_bytes(recipe.read_bytes())
    return recipe, copy


def test_info_returns_the_same_metadata_from_a_copied_recipe(copied_recipe):
    # Arrange
    import figrecipe as fr

    recipe, copy = copied_recipe
    expected = fr.info(recipe)

    # Act
    actual = fr.info(copy)

    # Assert
    assert (actual, expected["calls"][0]["id"]) == (expected, "trace")


def test_cli_info_prints_metadata_from_a_copied_recipe(copied_recipe):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    recipe, copy = copied_recipe
    runner = CliRunner()
    expected = runner.invoke(main, ["info", str(recipe), "--json"])

    # Act
    actual = runner.invoke(main, ["info", str(copy), "--json"])

    # Assert
    assert (expected.exit_code, actual.exit_code, actual.output) == (
        0,
        0,
        expected.output,
    ), actual.output


@pytest.mark.parametrize("command", ["reproduce", "extract"])
def test_recipe_data_commands_still_require_the_backing_files(copied_recipe, command):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    _, copy = copied_recipe

    # Act
    result = CliRunner().invoke(main, [command, str(copy)])

    # Assert
    assert (
        result.exit_code,
        "Data file missing:" in result.output,
        "figure_data/trace_x.csv" in result.output,
    ) == (1, True, True), result.output


def test_import__cli__info_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._info"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(
    ("env", "image_name"),
    [
        ({}, str),
        ({"FIGRECIPE_HOSTED": "1"}, str),
        ({"FIGRECIPE_HOSTED": "1"}, os.path.relpath),
    ],
    ids=["local", "hosted-absolute", "hosted-relative"],
)
def test_info_from_saved_image_matches_its_recipe(copied_recipe, env, image_name):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    recipe, _ = copied_recipe
    runner = CliRunner()
    expected = runner.invoke(main, ["info", str(recipe), "--json"])

    # Act
    actual = runner.invoke(
        main, ["info", image_name(recipe.with_suffix(".png")), "--json"], env=env
    )

    # Assert
    assert (expected.exit_code, actual.exit_code, actual.output) == (
        0,
        0,
        expected.output,
    ), actual.output


def test_extract_from_saved_image_exports_the_recipe_data(copied_recipe, tmp_path):
    # Arrange
    import json

    from click.testing import CliRunner

    from figrecipe._cli import main

    recipe, _ = copied_recipe
    image = recipe.with_suffix(".png")
    output = tmp_path / "exports"

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(image), "-o", str(output), "--format", "json"]
    )
    data = {file.name: json.loads(file.read_text()) for file in output.glob("*.json")}

    # Assert
    assert (result.exit_code, data) == (
        0,
        {"trace.json": {"x": [0, 1, 2], "y": [2, 5, 3]}},
    ), result.output


@pytest.mark.parametrize("command", ["info", "extract"])
def test_saved_image_without_a_recipe_names_the_expected_sidecar(
    copied_recipe, command
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    recipe, _ = copied_recipe
    image = recipe.with_name("orphan.png")
    image.write_bytes(recipe.with_suffix(".png").read_bytes())

    # Act
    result = CliRunner().invoke(main, [command, str(image)])

    # Assert
    assert (
        result.exit_code,
        "orphan.yaml" in result.output,
        "orphan.yml" in result.output,
    ) == (1, True, True), result.output


@pytest.mark.parametrize("source_kind", ["image", "directory", "zip"])
def test_python_info_reads_metadata_from_the_same_sources_as_cli(
    copied_recipe, tmp_path, source_kind
):
    # Arrange
    from zipfile import ZipFile

    import figrecipe as fr

    recipe, copy = copied_recipe
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "recipe.yaml").write_bytes(copy.read_bytes())
    archive = bundle.with_suffix(".zip")
    with ZipFile(archive, "w") as output:
        output.write(bundle / "recipe.yaml", "recipe.yaml")
    image = copy.with_suffix(".png")
    image.write_bytes(recipe.with_suffix(".png").read_bytes())
    source = {"image": image, "directory": bundle, "zip": archive}[source_kind]

    # Act
    metadata = fr.info(source)

    # Assert
    assert metadata == fr.info(recipe)
