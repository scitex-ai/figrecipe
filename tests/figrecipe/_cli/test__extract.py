"""Exercise extraction from figures saved through the public API."""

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
