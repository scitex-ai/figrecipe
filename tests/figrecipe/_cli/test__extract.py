"""Exercise extraction from figures saved through the public API."""

import csv
import json

import matplotlib.pyplot as plt
import numpy as np
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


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
