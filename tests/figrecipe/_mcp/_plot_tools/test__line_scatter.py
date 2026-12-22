"""The line, scatter and related tools, called as an MCP client calls them."""

import asyncio
import re

import pytest

pytest.importorskip("fastmcp")

MONTHS = [f"2025-{m}" for m in (10, 11, 12)] + [f"2026-{m:02d}" for m in range(1, 11)]
VALUES = [1.0, 1.1, 1.3, 1.2, 1.2, 1.4, 1.2, 1.5, 1.4, 1.6, 1.4, 1.7, 1.6]
HIGHER = [v + 1 for v in VALUES]

#: Every tool that draws against x: the name of its x, its other data.
TOOLS = {
    "plt_line": ("x", {"y": VALUES}),
    "plt_scatter": ("x", {"y": VALUES}),
    "plt_errorbar": ("x", {"y": VALUES, "yerr": [0.1] * 13}),
    "plt_step": ("x", {"y": VALUES}),
    "plt_stem": ("x", {"y": VALUES}),
    "plt_fill_between": ("x", {"y1": VALUES, "y2": [1.0] * 13}),
    "plt_stackplot": ("x", {"y_stacks": [VALUES, HIGHER], "legend": False}),
    "plt_semilogy": ("x", {"y": [10.0 ** (i % 4) for i in range(13)]}),
    "plt_bar": ("x", {"height": VALUES}),
    "fr_line": ("xx", {"values": VALUES}),
    "fr_shaded_line": (
        "xs",
        {"y_lower": VALUES, "y_middle": VALUES, "y_upper": HIGHER},
    ),
    "fr_mean_std": ("xx", {"values_2d": [VALUES, HIGHER]}),
    "fr_mean_ci": ("xx", {"values_2d": [VALUES, HIGHER]}),
    "fr_median_iqr": ("xx", {"values_2d": [VALUES, HIGHER]}),
}


def call(tool, folder, **arguments):
    """One real call through an MCP client, argument validation included."""
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    async def run():
        async with Client(mcp) as client:
            arguments["output_path"] = str(folder / "f.png")
            return (await client.call_tool(tool, arguments)).data

    return asyncio.run(run())


def reproduced_axes(result):
    """The matplotlib axes that the saved recipe draws."""
    import figrecipe as fr

    _, ax = fr.reproduce(result["recipe_path"])
    mpl_ax = getattr(ax, "_ax", ax)
    mpl_ax.figure.canvas.draw()
    return mpl_ax


def shown(mpl_ax):
    """Text of the x tick labels inside the view."""
    lo, hi = sorted(mpl_ax.get_xlim())
    ticks = mpl_ax.xaxis.get_major_ticks()
    return [t.label1.get_text() for t in ticks if lo <= t.get_loc() <= hi]


@pytest.mark.parametrize("tool", TOOLS)
def test_monthly_x_shows_a_subset_of_the_real_months(tool, tmp_path):
    # Arrange
    key, data = TOOLS[tool]
    # Act
    result = call(tool, tmp_path, **{key: MONTHS}, **data)
    # Assert: every n-th month; how many fit depends on the host's font.
    every_nth = [MONTHS[::n] for n in range(2, 7)]
    assert shown(reproduced_axes(result)) in every_nth


@pytest.mark.parametrize("tool", TOOLS)
def test_recipe_reproduces_the_monthly_figure_exactly(tool, tmp_path):
    # Arrange
    import matplotlib.pyplot as plt
    import numpy as np

    import figrecipe as fr

    key, data = TOOLS[tool]
    result = call(tool, tmp_path, **{key: MONTHS}, **data)
    # Act
    fig, _ = fr.reproduce(result["recipe_path"])
    fr.save(fig, tmp_path / "again.png", validate=False, verbose=False)
    # Assert
    again, first = tmp_path / "again.png", result["image_path"]
    assert np.array_equal(plt.imread(again), plt.imread(first))


@pytest.mark.parametrize("tool", TOOLS)
def test_too_few_x_values_are_refused(tool, tmp_path):
    # Arrange
    key, data = TOOLS[tool]
    # Act
    # Assert
    with pytest.raises(Exception, match="x has 4 values but .* has 13"):
        call(tool, tmp_path, **{key: MONTHS[:4]}, **data)


@pytest.mark.parametrize("tool", TOOLS)
def test_mixed_numbers_and_text_are_refused(tool, tmp_path):
    # Arrange
    key, data = TOOLS[tool]
    # Act
    # Assert
    with pytest.raises(Exception, match="x mixes text"):
        call(tool, tmp_path, **{key: [1, *MONTHS[1:]]}, **data)


@pytest.mark.parametrize("tool", TOOLS)
def test_x_description_shows_a_monthly_example(tool):
    # Arrange
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    async def schemas():
        async with Client(mcp) as client:
            return {t.name: t.inputSchema for t in await client.list_tools()}

    # Act
    x = asyncio.run(schemas())[tool]["properties"][TOOLS[tool][0]]
    # Assert
    assert re.search(
        r'numbers,\s+dates\s+or\s+labels.*\["2025-10", "2025-11", "2025-12"\]',
        x["description"],
        re.I | re.S,
    )


def test_plain_numbers_are_unchanged(tmp_path):
    # Arrange
    x = [float(i) for i in range(1, 14)]
    # Act
    result = call("plt_line", tmp_path, x=x, y=VALUES)
    # Assert
    assert list(reproduced_axes(result).lines[0].get_xdata()) == x


@pytest.mark.parametrize(
    "column, expected",
    [("month", MONTHS[::4]), ("name", list("ABCDEFGHIJKLM"))],
)
def test_data_file_column_of_dates_or_labels(column, expected, tmp_path):
    # Arrange
    data_file = tmp_path / "d.csv"
    rows = [f"{m},{n},{v}" for m, n, v in zip(MONTHS, "ABCDEFGHIJKLM", VALUES)]
    data_file.write_text("month,name,value\n" + "\n".join(rows))
    # Act
    result = call("plt_line", tmp_path, x=column, y="value", data_file=str(data_file))
    # Assert
    assert shown(reproduced_axes(result)) == expected


def test_shaded_bounds_from_data_file_columns(tmp_path):
    # Arrange
    data_file = tmp_path / "d.csv"
    rows = [f"{m},{v},{h}" for m, v, h in zip(MONTHS, VALUES, HIGHER)]
    data_file.write_text("month,value,high\n" + "\n".join(rows))
    columns = {"xs": "month", "y_lower": "value", "y_middle": "value"}
    # Act
    result = call(
        "fr_shaded_line", tmp_path, y_upper="high", data_file=str(data_file), **columns
    )
    # Assert
    assert list(reproduced_axes(result).lines[0].get_ydata()) == VALUES


def test_column_name_without_data_file_is_refused(tmp_path):
    # Arrange
    arguments = {"x": "month", "y": VALUES}
    # Act
    # Assert
    with pytest.raises(Exception, match="also give data_file"):
        call("plt_line", tmp_path, **arguments)


def test_xlim_can_be_two_of_the_dates(tmp_path):
    # Arrange
    limits = ["2026-01", "2026-06"]
    # Act
    result = call("plt_line", tmp_path, x=MONTHS, y=VALUES, xlim=limits)
    # Assert
    assert shown(reproduced_axes(result)) == ["2026-01", "2026-03", "2026-05"]


def test_line_draws_its_error_bars(tmp_path):
    # Arrange
    yerr = [0.1] * 13
    # Act
    result = call("plt_line", tmp_path, x=MONTHS, y=VALUES, yerr=yerr)
    # Assert
    assert len(reproduced_axes(result).containers) == 1


def test_fr_line_uses_the_numeric_x_it_was_given(tmp_path):
    # Arrange
    xx = [float(i) for i in range(100, 113)]
    # Act
    result = call("fr_line", tmp_path, values=VALUES, xx=xx)
    # Assert
    assert list(reproduced_axes(result).lines[0].get_xdata()) == xx


def test_fr_line_invents_no_axis_label(tmp_path):
    # Arrange
    arguments = {"values": VALUES}
    # Act
    result = call("fr_line", tmp_path, **arguments)
    # Assert
    assert reproduced_axes(result).get_xlabel() == ""


def refusal(tool, folder, **arguments):
    """The text an MCP client gets back when the tool refuses the call."""
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    arguments["output_path"] = str(folder / "f.png")

    async def run():
        async with Client(mcp) as client:
            result = await client.call_tool(tool, arguments, raise_on_error=False)
            return result.is_error, result.content[0].text

    return asyncio.run(run())


def test_thirteen_months_without_years_are_told_what_to_do(tmp_path):
    # Arrange
    months = [f"{m}月" for m in (10, 11, 12, *range(1, 11))]
    # Act
    answer = refusal("plt_line", tmp_path, x=months, y=VALUES)
    # Assert
    assert answer == (
        True,
        "Error calling tool 'plt_line': line: x repeats a label: '10月' appears 2 "
        "times (positions 1 and 13). Points with the same label would share one "
        "place. Make each label unique. If these are months of different years, "
        "add the year from your data, in the form 2025年10月 and 2026年10月 "
        "(example years only).",
    )


def test_numeric_xlim_on_dates_is_told_to_pass_dates(tmp_path):
    # Arrange
    limits = [0, 5]
    # Act
    answer = refusal("plt_line", tmp_path, x=MONTHS, y=VALUES, xlim=limits)
    # Assert
    assert answer == (
        True,
        "Error calling tool 'plt_line': xlim was given the number 0, but x holds "
        "dates. Pass dates instead, written like x, e.g. "
        "xlim=['2025-10', '2026-10'].",
    )
