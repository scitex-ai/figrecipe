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


@pytest.fixture
def recorded_line(tmp_path):
    import matplotlib.pyplot as plt

    import figrecipe as fr

    path = tmp_path / "line.yaml"
    fig, ax = fr.subplots()
    ax.plot([0, 1], [1, 3], id="line")
    try:
        fig.save_recipe(path)
    finally:
        plt.close(fig.fig)
    return path


@pytest.mark.parametrize(
    ("output_name", "options", "expected_name", "signature"),
    [
        ("export", ["-f", "svg"], "export.svg", b"<svg"),
        ("export.pdf", [], "export.pdf", b"%PDF"),
    ],
)
def test_reproduce_reports_the_exported_image_format(
    recorded_line, tmp_path, output_name, options, expected_name, signature
):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / output_name
    expected = tmp_path / expected_name
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), *options]
    )
    # Assert
    assert (
        result.exit_code,
        expected.is_file() and signature in expected.read_bytes()[:1024],
        f"Saved: {expected}" in result.stdout,
    ) == (0, True, True), result.output


@pytest.mark.parametrize("dpi", ["0", "-10"])
def test_reproduce_rejects_non_positive_dpi(recorded_line, tmp_path, dpi):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / "export.png"

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), "--dpi", dpi]
    )

    # Assert
    assert (
        result.exit_code,
        "Invalid value for '--dpi'" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


def test_reproduce_refuses_conflicting_format_and_extension(recorded_line, tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    output = tmp_path / "export.png"
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output), "-f", "svg"]
    )
    # Assert
    assert (
        result.exit_code,
        "does not match" in result.output,
        output.exists(),
    ) == (2, True, False), result.output


def test_reproduce_refuses_to_overwrite_the_input_recipe(recorded_line):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    before = recorded_line.read_bytes()
    output = recorded_line.with_suffix(".png")
    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(recorded_line), "-o", str(output)]
    )
    # Assert
    assert (
        result.exit_code,
        "would overwrite" in result.output,
        recorded_line.read_bytes(),
        output.exists(),
    ) == (2, True, before, False), result.output


@pytest.fixture
def incomplete_recipe(recorded_line):
    text = recorded_line.read_text(encoding="utf-8")
    changed = text.replace("function: plot", "function: unavailable_plot_tool", 1)
    assert changed != text
    recipe = recorded_line.with_name("incomplete.yaml")
    recipe.write_text(changed, encoding="utf-8")
    return recipe


@pytest.mark.parametrize("command", ["reproduce", "validate"])
def test_incomplete_replay_fails_with_the_skipped_operation(incomplete_recipe, command):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    image = incomplete_recipe.with_suffix(".reproduced.png")
    # Act
    result = CliRunner().invoke(main, [command, str(incomplete_recipe)])
    # Assert
    assert (
        result.exit_code,
        "incomplete" in result.output,
        "unavailable_plot_tool" in result.output,
        image.exists(),
    ) == (1, True, True, False), result.output


def test_validation_result_records_an_incomplete_replay(incomplete_recipe):
    # Arrange
    from figrecipe import validate

    # Act
    result = validate(incomplete_recipe)
    # Assert
    assert (
        result.valid,
        len(result.replay_warnings),
        "unavailable_plot_tool" in result.message,
    ) == (False, 1, True)
