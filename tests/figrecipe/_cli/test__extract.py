"""Exercise extraction from figures saved through the public API."""

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


def test_extract_zip_help_example_writes_the_documented_default(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="line")
        bundle = fr.save_bundle(fig, tmp_path / "figure.plt.zip")
    finally:
        plt.close(fig.fig)
    runner = CliRunner()
    destination = tmp_path / "figure.plt_data" / "line.csv"

    # Act
    help_result = runner.invoke(main, ["extract", "--help"])
    result = runner.invoke(main, ["extract", str(bundle)])
    with destination.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))

    # Assert
    assert (
        result.exit_code,
        rows,
        help_result.exit_code,
        "figrecipe extract figure.plt.zip" in help_result.output,
        f"{destination.parent.name}/" in help_result.output,
        "Existing exports there may be replaced when you set --output."
        in " ".join(help_result.output.split()),
    ) == (0, [{"x": "0", "y": "3"}, {"x": "2", "y": "7"}], 0, True, True, True), (
        result.output,
        help_result.output,
    )


@pytest.fixture
def two_panel_recipe(tmp_path):
    fig, axes = fr.subplots(1, 2, panel_labels=False)
    try:
        axes[0].plot([0, 1], [4, 7], id="trace")
        axes[1].plot([0, 1], [9, 11], id="trace")
        path = tmp_path / "figure.yaml"
        fig.save_recipe(path)
        return path
    finally:
        plt.close(fig.fig)


@pytest.mark.parametrize(
    ("axes_key", "values"), [("ax_0_0", [4, 7]), ("r0c1", [9, 11])]
)
def test_extract_selects_subplot_before_matching_trace_ids(
    tmp_path, two_panel_recipe, axes_key, values
):
    # Arrange
    output = tmp_path / "selected"
    # Act
    result = CliRunner().invoke(
        main,
        [
            "extract",
            str(two_panel_recipe),
            "--axes",
            axes_key,
            "-f",
            "json",
            "-o",
            str(output),
        ],
    )
    exported = {
        file.name: json.loads(file.read_text()) for file in output.glob("*.json")
    }
    # Assert
    assert (result.exit_code, exported) == (
        0,
        {"trace.json": {"x": [0, 1], "y": values}},
    )


def test_extract_lists_available_axes_for_unknown_key(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "--axes", "r7c2", "-o", str(output)]
    )
    # Assert
    assert (
        result.exit_code,
        "Unknown axes 'r7c2'" in result.output,
        "r0c0, r0c1" in result.output,
        output.exists(),
    ) == (1, True, True, False)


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


def _read_npz_data(path):
    with np.load(path, allow_pickle=False) as archive:
        return {key: archive[key].tolist() for key in archive.files}


@pytest.mark.parametrize("hard_link", [False, True])
def test_extract_refuses_to_overwrite_a_recipe_data_file(tmp_path, hard_link):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="line")
        ax.plot([0, 5], [2, 9], id="line_x")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)
    inputs = tmp_path / "figure_data"
    backing = inputs / "line_x.csv"
    original = backing.read_bytes()
    export = tmp_path / "extracted"
    destination = inputs
    options = []
    if hard_link:
        destination = tmp_path / "linked"
        destination.mkdir()
        (destination / backing.name).hardlink_to(backing)
        options = ["-o", str(destination)]

    # Act
    runner = CliRunner()
    blocked = runner.invoke(main, ["extract", str(recipe), *options])
    partial_output = (destination / "line.csv").exists()
    alternate = runner.invoke(main, ["extract", str(recipe), "-o", str(export)])
    result = export / "line_x.csv"

    # Assert
    assert (
        blocked.exit_code,
        str(destination / backing.name) in blocked.output,
        "--output" in blocked.output,
        backing.read_bytes(),
        partial_output,
        alternate.exit_code,
        result.read_text(encoding="utf-8") if result.exists() else None,
    ) == (2, True, True, original, False, 0, "x,y\n0,2\n5,9\n"), (
        blocked.output + alternate.output
    )


def test_extract_refuses_to_overwrite_single_csv_backing_data(tmp_path):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="figure")
        fig.save_recipe(recipe, csv_format="single")
    finally:
        plt.close(fig.fig)
    backing = recipe.with_suffix(".csv")
    original = backing.read_bytes()

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), "-o", str(tmp_path)])

    # Assert
    assert (
        result.exit_code,
        str(backing) in result.output,
        backing.read_bytes(),
    ) == (2, True, original), result.output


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


def test_extract_npz_keeps_ordinary_trace_keys(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"

    # Act
    result = CliRunner().invoke(
        main,
        [
            "extract",
            str(two_panel_recipe),
            "--axes",
            "r0c0",
            "-f",
            "npz",
            "-o",
            str(output),
        ],
    )

    # Assert
    with np.load(output / "trace.npz", allow_pickle=False) as archive:
        exported = {key: archive[key].tolist() for key in archive.files}
    assert (result.exit_code, exported) == (0, {"x": [0, 1], "y": [4, 7]})


def test_extract_keeps_repeated_trace_ids_across_panels(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(output)]
    )
    exported = {
        file.name: json.loads(file.read_text(encoding="utf-8"))
        for file in output.glob("*.json")
    }

    # Assert
    assert (result.exit_code, exported) == (
        0,
        {
            "trace.json": {"x": [0, 1], "y": [4, 7]},
            "trace-2.json": {"x": [0, 1], "y": [9, 11]},
        },
    )


def test_extract_does_not_rename_an_explicitly_suffixed_trace(tmp_path):
    # Arrange
    fig, axes = fr.subplots(1, 2, panel_labels=False)
    path = tmp_path / "figure.yaml"
    try:
        axes[0].plot([0, 1], [4, 7], id="trace")
        axes[1].plot([0, 1], [9, 11], id="trace")
        axes[1].plot([0, 1], [12, 14], id="trace-2")
        fig.save_recipe(path)
    finally:
        plt.close(fig.fig)

    # Act
    data = fr.extract_data(path)
    values = {name: series["y"].tolist() for name, series in data.items()}

    # Assert
    assert values == {"trace": [4, 7], "trace-3": [9, 11], "trace-2": [12, 14]}


@pytest.mark.parametrize("kind", ["default", "explicit", "parent"])
def test_extract_explains_blocked_output_directory(tmp_path, kind):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(recipe, data_format="inline")
    finally:
        plt.close(fig.fig)
    occupied = tmp_path / "figure_data"
    occupied.write_bytes(b"existing file")
    output = occupied / "nested" if kind == "parent" else occupied
    options = [] if kind == "default" else ["--output", str(output)]

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), *options])

    # Assert
    assert (
        result.exit_code,
        f"Could not create output directory '{output}'" in result.output,
        "Choose a different directory with --output." in result.output,
        occupied.read_bytes(),
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, True, b"existing file", ["figure.yaml", "figure_data"])


@pytest.mark.parametrize("export_format", ["csv", "json", "npz"])
def test_extract_identifies_blocked_output_file(
    tmp_path, two_panel_recipe, export_format
):
    # Arrange
    output = tmp_path / "selected"
    blocked = output / f"trace.{export_format}"
    blocked.mkdir(parents=True)
    marker = blocked / "keep"
    marker.write_bytes(b"existing data")

    # Act
    result = CliRunner().invoke(
        main,
        ["extract", str(two_panel_recipe), "-f", export_format, "-o", str(output)],
    )

    # Assert
    assert (
        result.exit_code,
        f"Could not write extracted data to '{blocked}'" in result.output,
        "Choose a different directory with --output." in result.output,
        "Extracted:" in result.output or "Data saved to:" in result.output,
        marker.read_bytes(),
    ) == (1, True, True, False, b"existing data")


@pytest.mark.parametrize(
    ("filename", "directory"),
    [("recipe.yaml", "chart.v1"), ("recipe.yml", "chart.yaml")],
)
def test_extract_accepts_bundle_directory_with_recipe_and_backing_data(
    tmp_path, filename, directory
):
    # Arrange
    bundle = tmp_path / directory
    bundle.mkdir()
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(bundle / filename)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(bundle), "-f", "json"])
    target = tmp_path / f"{directory}_data" / "trace.json"
    data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None

    # Assert
    assert (result.exit_code, data) == (0, {"x": [0, 1], "y": [4, 7]}), result.output


def test_extract_reports_missing_recipe_in_bundle_directory(tmp_path):
    # Arrange
    bundle = tmp_path / "empty_bundle"
    bundle.mkdir()

    # Act
    result = CliRunner().invoke(main, ["extract", str(bundle)])

    # Assert
    assert (
        result.exit_code,
        f"No recipe found in directory {bundle}." in result.output,
        (tmp_path / "empty_bundle_data").exists(),
    ) == (1, True, False)


def test_recipe_commands_read_yaml_and_backing_data_from_shared_zip(tmp_path):
    # Arrange
    from pathlib import Path
    from zipfile import ZipFile

    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2, 4], [3, 7, 9], id="trace")
        bundle = fr.save_bundle(fig, tmp_path / "shared.figure.zip")
    finally:
        plt.close(fig.fig)
    original = bundle.read_bytes()
    with ZipFile(bundle) as archive:
        members = [Path(name) for name in archive.namelist()]

    # Act
    runner = CliRunner()
    info = runner.invoke(main, ["info", str(bundle), "--json"])
    extraction = runner.invoke(main, ["extract", str(bundle), "-f", "json"])
    target = tmp_path / "shared.figure_data" / "trace.json"
    metadata = json.loads(info.output) if info.exit_code == 0 else {}
    data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None

    # Assert
    assert (
        any(member.name == "recipe.yaml" for member in members),
        any("recipe_data" in member.parts for member in members),
        info.exit_code,
        [call["id"] for call in metadata.get("calls", [])],
        extraction.exit_code,
        data,
        bundle.read_bytes() == original,
    ) == (True, True, 0, ["trace"], 0, {"x": [0, 2, 4], "y": [3, 7, 9]}, True), (
        info.output + extraction.output
    )


@pytest.mark.parametrize("command", ["info", "extract"])
def test_recipe_commands_name_missing_recipe_in_legacy_zip(tmp_path, command):
    # Arrange
    from zipfile import ZipFile

    source = tmp_path / "legacy.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("spec.json", '{"axes": {}}')

    # Act
    result = CliRunner().invoke(main, [command, str(source)])

    # Assert
    assert (
        result.exit_code,
        "Expected recipe.yaml" in result.output,
        (tmp_path / "legacy_data").exists(),
    ) == (1, True, False), result.output


@pytest.mark.parametrize("command", ["info", "extract"])
def test_recipe_commands_name_source_zip_after_recipe_parse_failure(tmp_path, command):
    # Arrange
    from zipfile import ZipFile

    source = tmp_path / "incomplete.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("recipe.yaml", "title: An unrelated document")

    # Act
    result = CliRunner().invoke(main, [command, str(source)])

    # Assert
    assert (
        result.exit_code,
        str(source) in result.output,
        "Expected a FigRecipe YAML recipe" in result.output,
    ) == (1, True, True), result.output


@pytest.mark.parametrize("export_format", ["csv", "json", "npz"])
def test_extract_keeps_existing_default_export(
    tmp_path, two_panel_recipe, export_format
):
    # Arrange
    output = tmp_path / "figure_data"
    output.mkdir(exist_ok=True)
    occupied = output / f"trace-2.{export_format}"
    occupied.write_bytes(b"existing export")

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", export_format]
    )

    # Assert
    assert (
        result.exit_code,
        str(occupied) in result.output,
        "--output" in result.output,
        occupied.read_bytes(),
        (output / f"trace.{export_format}").exists(),
    ) == (1, True, True, b"existing export", False)


@pytest.mark.parametrize("existing_target", [False, True])
def test_extract_keeps_target_of_default_output_symlink(
    tmp_path, two_panel_recipe, existing_target
):
    # Arrange
    output = tmp_path / "figure_data"
    output.mkdir(exist_ok=True)
    target = tmp_path / "other report.json"
    if existing_target:
        target.write_bytes(b"other report")
    link = output / "trace.json"
    link.symlink_to(target)

    # Act
    result = CliRunner().invoke(main, ["extract", str(two_panel_recipe), "-f", "json"])

    # Assert
    content = target.read_bytes() if target.is_file() else None
    assert (result.exit_code, link.is_symlink(), content) == (
        1,
        True,
        b"other report" if existing_target else None,
    )


def test_extract_replaces_export_in_explicit_directory(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "chosen"
    output.mkdir()
    existing = output / "trace.json"
    existing.write_bytes(b"old report")

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(output)]
    )

    # Assert
    actual = json.loads(existing.read_text(encoding="utf-8"))
    assert (result.exit_code, actual) == (0, {"x": [0, 1], "y": [4, 7]})


@pytest.mark.parametrize("bundled", [False, True])
def test_extract_identifies_malformed_yaml(tmp_path, bundled):
    # Arrange
    source = tmp_path / ("chart bundle" if bundled else "chart recipe.yml")
    if bundled:
        source.mkdir()
    recipe = source / "recipe.yaml" if bundled else source
    recipe.write_text("axes: [", encoding="utf-8")
    output = tmp_path / "extracted"

    # Act
    result = CliRunner().invoke(main, ["extract", str(source), "--output", str(output)])

    # Assert
    assert (
        result.exit_code,
        str(recipe) in result.output,
        "line 1" in result.output,
        output.exists(),
    ) == (1, True, True, False)


@pytest.mark.parametrize("source", [".", ".."])
def test_extract_uses_bundle_name_for_dot_directories(tmp_path, source):
    # Arrange
    bundle = tmp_path / "chart.v1"
    child = bundle / "subdir"
    child.mkdir(parents=True)
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(bundle / "recipe.yaml")
    finally:
        plt.close(fig.fig)
    # Act
    result = subprocess.run(
        [sys.executable, "-m", "figrecipe", "extract", source, "-f", "json"],
        cwd=bundle if source == "." else child,
        env={**os.environ, "PYTHONPATH": str(Path(fr.__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=30,
    )
    exported = tmp_path / "chart.v1_data" / "trace.json"
    data = json.loads(exported.read_text()) if exported.is_file() else None
    # Assert
    assert (result.returncode, data) == (0, {"x": [0, 1], "y": [4, 7]}), result.stderr
