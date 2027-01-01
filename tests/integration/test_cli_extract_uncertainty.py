"""Exercise uncertainty and asymmetric error exports through the CLI."""

import csv
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


@pytest.fixture(params=["per-point", "broadcast"])
def error_recipe(request, tmp_path):
    x_errors = [[1, 2, 3], [4, 5, 6]] if request.param == "per-point" else [[1], [4]]
    y_errors = [[2, 3, 4], [5, 6, 7]]
    fig, ax = fr.subplots()
    recipe = tmp_path / "errors.yaml"
    try:
        ax.errorbar(
            [10, 20, 30], [40, 50, 60], xerr=x_errors, yerr=y_errors, id="error"
        )
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)
    return recipe, x_errors, y_errors


def test_asymmetric_csv_keeps_both_errors_on_each_point_row(error_recipe):
    # Arrange
    recipe, x_errors, _ = error_recipe
    low_x, high_x = np.broadcast_to(x_errors, (2, 3)).tolist()

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    path = recipe.parent / "errors_data" / "error.csv"
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.reader(stream))

    # Assert
    assert (result.exit_code, rows) == (
        0,
        [
            ["x", "y", "yerr_lower", "yerr_upper", "xerr_lower", "xerr_upper"],
            ["10", "40", "2", "5", str(low_x[0]), str(high_x[0])],
            ["20", "50", "3", "6", str(low_x[1]), str(high_x[1])],
            ["30", "60", "4", "7", str(low_x[2]), str(high_x[2])],
        ],
    )


def test_asymmetric_csv_empty_plot_has_no_data_rows(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    recipe = tmp_path / "errors.yaml"
    try:
        ax.errorbar([], [], yerr=[[1], [4]], id="error")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    with (tmp_path / "errors_data" / "error.csv").open(newline="") as stream:
        rows = list(csv.reader(stream))

    # Assert
    assert (result.exit_code, rows) == (0, [["x", "y", "yerr_lower", "yerr_upper"]])


@pytest.mark.parametrize(
    ("method", "axis", "position", "extent"),
    [("bar", "yerr", "x", "height"), ("barh", "xerr", "y", "width")],
)
@pytest.mark.parametrize(
    ("coordinates", "sizes", "expected_rows"),
    [([0, 1], [10, 20], [["0", "10", "1", "4"], ["1", "20", "1", "4"]]), ([], 1, [])],
    ids=["two-bars", "empty-bars"],
)
def test_asymmetric_csv_broadcasts_bar_errors(
    tmp_path, method, axis, position, extent, coordinates, sizes, expected_rows
):
    # Arrange
    fig, ax = fr.subplots()
    recipe = tmp_path / "bars.yaml"
    try:
        getattr(ax, method)(coordinates, sizes, id="bars", **{axis: [[1], [4]]})
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    with (tmp_path / "bars_data" / "bars.csv").open(newline="") as stream:
        rows = list(csv.reader(stream))

    # Assert
    assert (result.exit_code, rows) == (
        0,
        [[position, extent, f"{axis}_lower", f"{axis}_upper"], *expected_rows],
    )


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_npz(path):
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name].tolist() for name in archive.files}


@pytest.mark.parametrize(
    ("extension", "read"), [("json", _read_json), ("npz", _read_npz)]
)
def test_asymmetric_structured_exports_keep_original_shape(
    error_recipe, extension, read
):
    # Arrange
    recipe, x_errors, y_errors = error_recipe

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), "--format", extension])
    path = recipe.parent / "errors_data" / f"error.{extension}"
    data = read(path)

    # Assert
    assert (result.exit_code, data) == (
        0,
        {"x": [10, 20, 30], "y": [40, 50, 60], "yerr": y_errors, "xerr": x_errors},
    )


def _read_csv_data(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "expected"),
    [
        (
            "errorbar",
            ("time", "mean", "error"),
            {"xerr": "half_width"},
            [
                ["x", "y", "yerr", "xerr"],
                ["0", "4", "1", "0.2"],
                ["1", "7", "2", "0.4"],
            ],
        ),
        (
            "fill_between",
            (),
            {"x": "time", "y1": "mean", "y2": "lower", "where": "mask"},
            [
                ["x", "y", "y2", "where"],
                ["0", "4", "3", "True"],
                ["1", "7", "5", "False"],
            ],
        ),
        (
            "fill_betweenx",
            ("time", "mean", "lower", "mask"),
            {},
            [
                ["y", "x1", "x2", "where"],
                ["0", "4", "3", "True"],
                ["1", "7", "5", "False"],
            ],
        ),
        (
            "fill_between",
            ([0, 1], [4, 7], [3, 5]),
            {},
            [["x", "y", "y2"], ["0", "4", "3"], ["1", "7", "5"]],
        ),
        (
            "fill_betweenx",
            ([0, 1], [4, 7], [3, 5], [True, True], "mid", True),
            {},
            [
                ["y", "x1", "x2", "where", "step", "interpolate"],
                ["0", "4", "3", "True", "mid", "True"],
                ["1", "7", "5", "True", "", ""],
            ],
        ),
    ],
    ids=["named-errorbar", "named-fill", "named-fill-x", "direct-fill", "literal-step"],
)
def test_extract_csv_includes_uncertainty_data(
    tmp_path, method, args, kwargs, expected
):
    # Arrange
    table = pd.DataFrame(
        {
            "time": [0, 1],
            "mean": [4, 7],
            "lower": [3, 5],
            "error": [1, 2],
            "half_width": [0.2, 0.4],
            "mask": [True, False],
        }
    )
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        getattr(ax, method)(*args, data=table, id="uncertainty", **kwargs)
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    output = tmp_path / "figure_data" / "uncertainty.csv"
    rows = _read_csv_data(output) if output.exists() else None

    # Assert
    assert (result.exit_code, rows) == (0, expected), result.output
