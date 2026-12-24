"""Bar tools, called as an MCP client calls them."""

import asyncio

import pytest

pytest.importorskip("fastmcp")

MONTHS = [f"2025-{m}" for m in (10, 11, 12)] + [f"2026-{m:02d}" for m in range(1, 11)]
VALUES = [1.07, 1.07, 1.09, 1.06, 1.06, 1.08, 1.06, 1.09, 1.08, 1.1, 1.08, 1.11, 1.1]


def call(tool, folder, **arguments):
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    async def run():
        async with Client(mcp) as client:
            arguments["output_path"] = str(folder / "f.png")
            return (await client.call_tool(tool, arguments)).data

    return asyncio.run(run())


def test_a_cut_bar_axis_is_reported(tmp_path):
    # Arrange
    bars = {"x": MONTHS, "height": VALUES}
    # Act
    result = call("plt_bar", tmp_path, ylim=[1.0, 1.15], **bars)
    # Assert
    assert result["warnings"] == [
        {
            "code": "bar_axis_not_zero",
            "message": "The y axis starts at 1.0, not 0: bar lengths overstate the "
            "differences. Say so next to the chart, or use a line chart.",
        }
    ]


def test_the_limit_is_drawn_as_asked(tmp_path):
    # Arrange
    import figrecipe as fr

    result = call("plt_bar", tmp_path, x=MONTHS, height=VALUES, ylim=[1.0, 1.15])
    # Act
    _, ax = fr.reproduce(result["recipe_path"])
    # Assert
    assert ax.get_ylim() == pytest.approx((1.0, 1.15))


def test_a_cut_bar_image_is_no_taller_than_a_whole_one(tmp_path):
    # Arrange
    import matplotlib.pyplot as plt

    whole = call("plt_bar", tmp_path, x=MONTHS, height=VALUES)
    height = plt.imread(whole["image_path"]).shape[0]
    # Act
    cut = call("plt_bar", tmp_path, x=MONTHS, height=VALUES, ylim=[1.0, 1.15])
    # Assert
    assert plt.imread(cut["image_path"]).shape[0] == pytest.approx(height, abs=12)


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("plt_bar", {"x": MONTHS, "height": VALUES}),
        ("plt_line", {"x": MONTHS, "y": VALUES, "ylim": [1.0, 1.15]}),
        ("plt_plot", {"spec": {"plots": [{"type": "line", "x": [1, 2], "y": [1, 2]}]}}),
    ],
)
def test_a_sound_figure_has_an_empty_list(tool, arguments, tmp_path):
    # Arrange
    # Act
    result = call(tool, tmp_path, **arguments)
    # Assert
    assert result["warnings"] == []


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("plt_bar", {"x": MONTHS, "height": VALUES}),
        ("plt_barh", {"y": MONTHS, "width": VALUES}),
    ],
)
def test_one_series_has_one_color(tool, arguments, tmp_path):
    # Arrange
    import figrecipe as fr

    result = call(tool, tmp_path, **arguments)
    # Act
    _, ax = fr.reproduce(result["recipe_path"])
    # Assert
    assert len({bar.get_facecolor() for bar in ax._ax.patches}) == 1


def test_listed_colors_go_to_the_bars_in_order(tmp_path):
    # Arrange
    from matplotlib.colors import to_hex

    import figrecipe as fr

    colors = ["#ff0000", "#00ff00", "#0000ff"]
    plot = {"type": "bar", "x": ["A", "B", "C"], "y": [1, 2, 3], "colors": colors}
    result = call("plt_plot", tmp_path, spec={"plots": [plot]})
    # Act
    _, ax = fr.reproduce(result["recipe_path"])
    # Assert
    assert [to_hex(bar.get_facecolor()) for bar in ax._ax.patches] == colors


@pytest.fixture
def table(tmp_path):
    path = tmp_path / "monthly.csv"
    path.write_text("month,count\nApr,12\nMay,18\nJun,15\n", encoding="utf-8")
    return str(path)


def drawn(result, horizontal):
    """{label: length} as somebody reads it off the chart."""
    import figrecipe as fr

    fig, _ = fr.reproduce(result["recipe_path"])
    ax = fig.get_axes()[0]
    axis = ax.yaxis if horizontal else ax.xaxis
    names = {round(at): t.get_text() for at, t in zip(axis.get_ticklocs(), axis.get_ticklabels())}
    if horizontal:
        return {names.get(round(p.get_y() + p.get_height() / 2)): p.get_width() for p in ax.patches}
    return {names.get(round(p.get_x() + p.get_width() / 2)): p.get_height() for p in ax.patches}


@pytest.mark.parametrize("tool, labels, lengths", [("plt_bar", "x", "height"), ("plt_barh", "y", "width")])
def test_a_table_is_drawn_with_a_bar_as_long_as_its_number(tmp_path, table, tool, labels, lengths):
    # Arrange
    columns = {labels: "month", lengths: "count", "data_file": table}
    # Act
    result = call(tool, tmp_path, **columns)
    # Assert
    assert drawn(result, tool == "plt_barh") == {"Apr": 12, "May": 18, "Jun": 15}


def test_lists_are_drawn_like_the_table(tmp_path):
    # Arrange
    bars = {"y": ["Apr", "May", "Jun"], "width": [12, 18, 15]}
    # Act
    result = call("plt_barh", tmp_path, **bars)
    # Assert
    assert drawn(result, True) == {"Apr": 12, "May": 18, "Jun": 15}


@pytest.mark.parametrize("tool, labels, lengths", [("plt_bar", "x", "height"), ("plt_barh", "y", "width")])
def test_column_names_without_a_file_are_refused(tmp_path, tool, labels, lengths):
    # Arrange
    from fastmcp.exceptions import ToolError

    # Act
    drawing = pytest.raises(ToolError, match="also give data_file")
    # Assert
    with drawing:
        call(tool, tmp_path, **{labels: "month", lengths: "count"})


def test_a_refused_chart_leaves_the_one_before(tmp_path):
    # Arrange
    from fastmcp.exceptions import ToolError

    before = open(call("plt_bar", tmp_path, x=["a", "b"], height=[1, 2])["image_path"], "rb").read()
    # Act
    try:
        call("plt_bar", tmp_path, x="month", height="count")
    except ToolError:
        pass
    # Assert
    assert (tmp_path / "f.png").read_bytes() == before


def test_labels_given_as_lengths_are_refused(tmp_path, table):
    # Arrange
    from fastmcp.exceptions import ToolError

    # Act
    drawing = pytest.raises(ToolError, match="wrong way round")
    # Assert
    with drawing:
        call("plt_barh", tmp_path, y="count", width="month", data_file=table)
