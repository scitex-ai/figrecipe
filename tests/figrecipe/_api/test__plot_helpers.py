"""Smoke import mirror for figrecipe._api._plot_helpers.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__api__plot_helpers_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._api._plot_helpers"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def data_plot(tmp_path):
    data = tmp_path / "measurements.csv"
    data.write_text("time,value\n1,4\n2,9\n", encoding="utf-8")
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "plots: [{type: line, data_file: measurements.csv, x: time, y: value}]\n",
        encoding="utf-8",
    )
    return spec, data


def test_plot_checks_the_actual_outputs_for_a_json_spec(tmp_path):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "spec.json"
    original = b'{"plots": [{"type": "line", "x": [0, 1], "y": [0, 2]}]}'
    spec.write_bytes(original)

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "--save-recipe", "-o", str(spec)]
    )

    # Assert
    assert (
        result.exit_code,
        spec.read_bytes(),
        spec.with_suffix(".png").is_file(),
        spec.with_suffix(".yaml").is_file(),
    ) == (0, original, True, True), result.output


def test_plot_refuses_to_overwrite_the_data_file_through_an_image_alias(data_plot):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec, data = data_plot
    original = data.read_bytes()
    output = spec.with_name("output.png")
    output.hardlink_to(data)

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "-o", str(output)])

    # Assert
    assert (
        result.exit_code,
        "would overwrite" in result.output,
        data.read_bytes(),
    ) == (1, True, original), result.output


def test_plot_refuses_recipe_alias_before_saving_the_image(data_plot):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec, data = data_plot
    original = data.read_bytes()
    output = spec.with_name("output.png")
    output.with_suffix(".yaml").symlink_to(data)

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "--save-recipe"]
    )

    # Assert
    assert (result.exit_code, output.exists(), data.read_bytes()) == (
        1,
        False,
        original,
    ), result.output


def test_plot_refuses_to_overwrite_the_spec_through_an_image_alias(data_plot):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec, _ = data_plot
    original = spec.read_bytes()
    output = spec.with_name("output.png")
    output.hardlink_to(spec)

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "-o", str(output)])

    # Assert
    assert (result.exit_code, spec.read_bytes()) == (1, original), result.output


def test_declarative_export_checks_standalone_arrays_before_writing(tmp_path):
    # Arrange
    import numpy as np

    from figrecipe._api._plot import create_figure_from_spec

    data = tmp_path / "values.npy"
    np.save(data, [4, 9])
    output = tmp_path / "output.png"
    output.hardlink_to(data)
    spec = {"plots": [{"type": "line", "x": [1, 2], "y": data.name}]}

    # Act
    # Assert
    with pytest.raises(ValueError, match="would overwrite a plot data file"):
        create_figure_from_spec(spec, output_path=output, data_directory=tmp_path)


def test_plot_keeps_input_inside_an_output_recipe_data_directory(data_plot):
    # Arrange
    from click.testing import CliRunner

    from figrecipe._cli import main

    spec, data = data_plot
    data_dir = spec.with_name("output_data")
    data_dir.mkdir()
    source = data.rename(data_dir / data.name)
    original = source.read_bytes()
    spec.write_text(
        "plots: [{type: line, data_file: output_data/measurements.csv, x: time, y: value}]\n",
        encoding="utf-8",
    )
    output = spec.with_name("output.png")

    # Act
    result = CliRunner().invoke(
        main, ["plot", str(spec), "-o", str(output), "--save-recipe"]
    )

    # Assert
    assert (result.exit_code, output.exists(), source.read_bytes()) == (
        1,
        False,
        original,
    ), result.output


@pytest.fixture
def hosted_process():
    import os

    previous = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("FIGRECIPE_HOSTED", None)
        else:
            os.environ["FIGRECIPE_HOSTED"] = previous


def test_host_can_export_inline_plot_without_a_project(tmp_path, hosted_process):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    output = tmp_path / "output.png"
    spec = {"plots": [{"type": "line", "x": [1, 2], "y": [4, 9]}]}

    # Act
    create_figure_from_spec(spec, output_path=output)

    # Assert
    assert output.is_file()


@pytest.mark.parametrize(
    ("field", "value"),
    [("ncols", 0), ("nrows", -1), ("ncols", True), ("nrows", 1.5), ("ncols", "2")],
)
def test_plot_names_the_invalid_grid_count(tmp_path, field, value):
    # Arrange
    import json

    from click.testing import CliRunner

    from figrecipe._cli import main

    spec = tmp_path / "grid.json"
    spec.write_text(
        json.dumps(
            {
                "figure": {"width_mm": 80, "height_mm": 60, field: value},
                "plots": [{"type": "line", "y": [1, 3]}],
            }
        ),
        encoding="utf-8",
    )

    # Act
    result = CliRunner().invoke(main, ["plot", str(spec), "--save-recipe"])

    # Assert
    assert (
        result.exit_code,
        f"figure.{field} must be a positive integer; got {value!r}" in result.output,
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, ["grid.json"]), result.output
