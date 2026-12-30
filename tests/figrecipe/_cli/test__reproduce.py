"""Smoke import mirror for figrecipe._cli._reproduce.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__cli__reproduce_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._cli._reproduce"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize("command", ["reproduce", "validate", "info"])
def test_recipe_commands_reject_a_plot_specification(tmp_path, command):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source = tmp_path / "spec.yaml"
    source.write_text("plots: [{type: line, x: [0, 1], y: [0, 2]}]\n", encoding="utf-8")
    # Act
    result = CliRunner().invoke(main, [command, str(source)])
    # Assert
    assert (
        result.exit_code,
        "figrecipe plot" in result.output,
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, [source.name]), result.output


@pytest.mark.parametrize("yaml", ["title: notes\n", "- unrelated\n", "axes: wrong\n"])
def test_validation_rejects_unrelated_yaml(tmp_path, yaml):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    source = tmp_path / "notes.yaml"
    source.write_text(yaml, encoding="utf-8")
    # Act
    result = CliRunner().invoke(main, ["validate", str(source)])
    # Assert
    assert (
        result.exit_code,
        "Expected a FigRecipe YAML recipe" in result.output,
    ) == (1, True), result.output
