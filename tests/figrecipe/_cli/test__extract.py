"""Exercise extraction from figures saved through the public API."""

import csv
import json

import matplotlib.pyplot as plt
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


@pytest.mark.parametrize("data_format", ["csv", "inline"])
def test_extract_json_preserves_boxplot_groups_of_different_lengths(tmp_path, data_format):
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
    result = CliRunner().invoke(main, ["extract", str(recipe), "-f", "json"])

    # Assert
    assert result.exit_code == 0, result.exception
    output = tmp_path / "figure_data" / "groups.json"
    assert json.loads(output.read_text(encoding="utf-8")) == {"x": groups}
