"""Exercise named, tabular, and grouped data exports through the CLI."""

import csv
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


@pytest.mark.parametrize("positional_count", [0, 1, 2])
def test_extract_csv_keeps_named_scatter_coordinates(tmp_path, positional_count):
    # Arrange
    coordinates = {"x": [0, 1], "y": [4, 7]}
    args = list(coordinates.values())[:positional_count]
    kwargs = dict(list(coordinates.items())[positional_count:])
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.scatter(*args, **kwargs, id="points")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    output = tmp_path / "figure_data" / "points.csv"
    rows = (
        list(csv.DictReader(output.read_text().splitlines())) if output.exists() else []
    )

    # Assert
    assert (result.exit_code, rows) == (
        0,
        [{"x": "0", "y": "4"}, {"x": "1", "y": "7"}],
    ), result.output


@pytest.mark.parametrize(
    ("plot_type", "coordinates", "positional_count"),
    [
        ("bar", {"x": ["A", "B"], "height": [4, 7]}, 0),
        ("bar", {"x": ["A", "B"], "height": [4, 7]}, 1),
        ("barh", {"y": ["A", "B"], "width": [4, 7]}, 0),
        ("barh", {"y": ["A", "B"], "width": [4, 7]}, 1),
        ("hist", {"x": [4, 7], "bins": [2, 5, 8]}, 0),
        ("hist", {"x": [4, 7], "bins": [2, 5, 8]}, 1),
        ("hist", {"x": [4, 7], "bins": [2, 5, 8]}, 2),
        ("hist", {"x": [4, 7], "bins": 3}, 2),
        ("hist", {"x": [4, 7], "bins": "auto"}, 2),
    ],
)
def test_extract_keeps_named_bar_and_histogram_data(
    tmp_path, plot_type, coordinates, positional_count
):
    # Arrange
    args = list(coordinates.values())[:positional_count]
    kwargs = dict(list(coordinates.items())[positional_count:])
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        getattr(ax, plot_type)(*args, **kwargs, id="trace")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), "-f", "json"])
    output = tmp_path / "figure_data" / "trace.json"
    exported = _read_json_data(output) if output.exists() else None

    # Assert
    assert (result.exit_code, exported) == (0, coordinates), result.output


@pytest.mark.parametrize(
    ("args", "kwargs", "expected"),
    [
        (([2, 5, 8],), {}, ["2", "5", "8"]),
        ((), {"bins": [2, 5, 8]}, ["2", "5", "8"]),
        ((2,), {}, ["2"]),
        ((), {"bins": 2}, ["2"]),
        (("auto",), {}, ["auto"]),
        ((), {"bins": "auto"}, ["auto"]),
        ((None,), {}, []),
        ((), {"bins": None}, []),
    ],
)
def test_extract_csv_keeps_explicit_histogram_bins(tmp_path, args, kwargs, expected):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.hist([4, 7], *args, **kwargs, id="hist")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    output = tmp_path / "figure_data" / "hist.csv"
    with output.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))

    # Assert
    assert (
        result.exit_code,
        [row["x"] for row in rows if row["x"]],
        [row["bins"] for row in rows if row.get("bins")],
        "bins" in rows[0],
    ) == (0, ["4", "7"], expected, bool(expected)), result.output


def test_extract_csv_preserves_categorical_bar_labels(tmp_path):
    # Arrange
    labels = ["one, two", 'three "quoted"', "four\nfive", "café"]
    heights = [1, 2, 3, 4]
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.bar(labels, heights, id="categories")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])

    # Assert
    output = tmp_path / "figure_data" / "categories.csv"
    with output.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert (result.exit_code, rows) == (
        0,
        [{"x": label, "height": str(height)} for label, height in zip(labels, heights)],
    )


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "expected"),
    [
        ("plot", ("time", "value"), {}, [["x", "y"], ["0", "4"], ["1", "7"]]),
        (
            "scatter",
            (),
            {"x": "time", "y": "value", "s": "mass"},
            [["x", "y", "s"], ["0", "4", "2"], ["1", "7", "3"]],
        ),
        (
            "scatter",
            ("time", "value", "mass"),
            {},
            [["x", "y", "s"], ["0", "4", "2"], ["1", "7", "3"]],
        ),
        (
            "scatter",
            ("time", "value", None, "mass"),
            {},
            [["x", "y", "c"], ["0", "4", "2"], ["1", "7", "3"]],
        ),
        (
            "scatter",
            (),
            {"x": "time", "y": "value", "s": None, "c": "mass"},
            [["x", "y", "c"], ["0", "4", "2"], ["1", "7", "3"]],
        ),
        (
            "bar",
            (),
            {"x": "label", "height": "value"},
            [["x", "height"], ["one", "4"], ["two", "7"]],
        ),
        (
            "barh",
            (),
            {"y": "label", "width": "value"},
            [["y", "width"], ["one", "4"], ["two", "7"]],
        ),
        (
            "hist",
            (),
            {"x": "value", "weights": "mass", "bins": 4},
            [["x", "weights", "bins"], ["4", "2", "4"], ["7", "3", ""]],
        ),
    ],
    ids=[
        "plot",
        "scatter-keywords",
        "scatter-size",
        "scatter-color",
        "scatter-color-keywords",
        "bar",
        "barh",
        "hist",
    ],
)
def test_extract_csv_resolves_table_columns(tmp_path, method, args, kwargs, expected):
    # Arrange
    table = pd.DataFrame(
        {"time": [0, 1], "value": [4, 7], "mass": [2, 3], "label": ["one", "two"]}
    )
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        getattr(ax, method)(*args, data=table, id="samples", **kwargs)
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe)])
    output = tmp_path / "figure_data" / "samples.csv"
    rows = _read_csv_data(output) if output.exists() else None

    # Assert
    assert (result.exit_code, rows) == (0, expected), result.output


def _read_json_data(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_csv_data(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


def _read_npz_data(path):
    with np.load(path, allow_pickle=False) as archive:
        return {key: archive[key].tolist() for key in archive.files}


@pytest.mark.parametrize("data_format", ["csv", "inline"])
@pytest.mark.parametrize(
    ("export_format", "read_data"),
    [("json", _read_json_data), ("csv", _read_csv_data), ("npz", _read_npz_data)],
    ids=["json", "csv", "npz"],
)
def test_extract_preserves_boxplot_groups_of_different_lengths(
    tmp_path, data_format, export_format, read_data
):
    # Arrange
    groups = [[1, 2, 3], [9, 5]]
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.boxplot(groups, id="groups")
        fig.save_recipe(recipe, data_format=data_format)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), "-f", export_format])

    output = tmp_path / "figure_data" / f"groups.{export_format}"
    exported = read_data(output) if result.exit_code == 0 else None

    # Assert
    expected = {
        "json": {"x": groups},
        "csv": [["x_0", "x_1"], ["1", "9"], ["2", "5"], ["3", ""]],
        "npz": {"x_0": groups[0], "x_1": groups[1]},
    }
    assert (result.exit_code, exported) == (0, expected[export_format]), (
        result.exception
    )
