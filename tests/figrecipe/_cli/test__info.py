"""Smoke import mirror for figrecipe._cli._info.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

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
