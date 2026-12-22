"""What the drawn figure shows, reported to a real MCP client as ``warnings``."""

import asyncio

import matplotlib.pyplot as plt
import pytest

from figrecipe._quality._figure_warnings import figure_warnings

pytest.importorskip("fastmcp")

LINE = {"type": "line", "x": [0, 1, 2], "y": [0, 1, 2]}
NAMES = ["A long tick label", "Another long label", "A third long label"]
#: A private-use character that no ordinary font draws.
NO_GLYPH = "\U000f1234"


def reported(folder, **spec):
    """``warnings`` as an MCP client receives them for one plt_plot call."""
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    spec = {"figure": {"width_mm": 40, "height_mm": 28, "style": "SCITEX"}, **spec}

    async def run():
        async with Client(mcp) as client:
            arguments = {"spec": spec, "output_path": str(folder / "f.png")}
            return (await client.call_tool("plt_plot", arguments)).data["warnings"]

    return asyncio.run(run())


def codes(warnings):
    return [w["code"] for w in warnings]


def test_a_sound_figure_reports_nothing(tmp_path):
    # Arrange: DejaVu Sans, which matplotlib ships, has every character
    spec = {"plots": [LINE], "title": "Müller title", "xlabel": "$t$ (s)"}
    # Act
    warnings = reported(tmp_path, **spec)
    # Assert
    assert warnings == []


def test_overlapping_tick_labels_are_named(tmp_path):
    # Arrange
    ticks = {"positions": [0, 1, 2], "labels": NAMES}
    # Act
    warnings = reported(tmp_path, plots=[LINE], xticks=ticks)
    # Assert
    assert warnings == [
        {
            "code": "tick_labels_overlap",
            "message": "The x tick labels are drawn over each other, e.g. "
            "'A long tick label' and 'Another long label'. Make the figure wider, "
            "or show fewer or shorter labels.",
        }
    ]


def test_turned_labels_side_by_side_do_not_overlap(tmp_path):
    # Arrange
    names = {**LINE, "x": NAMES}  # figrecipe turns these by 45 degrees
    # Act
    warnings = reported(tmp_path, plots=[names])
    # Assert
    assert warnings == []


def test_marks_the_caller_left_unclipped_are_reported(tmp_path):
    # Arrange
    unclipped = {**LINE, "clip_on": False}
    # Act
    warnings = reported(tmp_path, plots=[unclipped], ylim=[0.5, 1.5])
    # Assert
    assert codes(warnings) == ["marks_outside_axes"]


def test_marks_the_style_left_unclipped_are_cut_not_reported(tmp_path):
    # Arrange
    spec = {"plots": [LINE], "ylim": [0.5, 1.5]}
    # Act
    warnings = reported(tmp_path, **spec)
    # Assert
    assert warnings == []


def test_a_character_without_a_glyph_is_named(tmp_path):
    # Arrange
    spec = {"plots": [LINE], "title": f"Title {NO_GLYPH}"}
    # Act
    warnings = reported(tmp_path, **spec)
    # Assert
    assert (codes(warnings), "U+F1234" in warnings[0]["message"]) == (
        ["missing_glyphs"],
        True,
    )


def test_several_problems_are_all_reported(tmp_path):
    # Arrange
    bars = {"type": "bar", "x": [0, 1, 2], "y": [2, 3, 4]}
    ticks = {"positions": [0, 1, 2], "labels": NAMES}
    # Act
    warnings = reported(
        tmp_path, plots=[bars], ylim=[1, 5], xticks=ticks, title=NO_GLYPH
    )
    # Assert
    assert codes(warnings) == [
        "tick_labels_overlap",
        "bar_axis_not_zero",
        "missing_glyphs",
    ]


def test_y_tick_labels_are_checked_too():
    # Arrange
    fig, ax = plt.subplots(figsize=(3, 1))
    # Act
    ax.set_yticks([0.50, 0.51], labels=["one", "two"])
    # Assert
    assert codes(figure_warnings(fig)) == ["tick_labels_overlap"]
