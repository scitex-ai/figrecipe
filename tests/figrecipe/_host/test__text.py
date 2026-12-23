"""Numbers written as texts, and texts written from numbers, in a host."""

import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._ranges import check_argument
from figrecipe._host._work import check_call
from tests.figrecipe._host._recipes import (
    SIGNAL,
    _add_call,
    _add_setting,
    message,
)

POINTS = [[1, 2], [1, 2]]
PICTURE = [[[1, 2], [3, 4]]]


@pytest.mark.parametrize(
    "change, told",
    [
        (_add_call("imshow", PICTURE, filterrad="1e9"), "filterrad"),
        (_add_call("imshow", PICTURE, filterrad=" 1_000_000 "), "filterrad"),
        (_add_call("imshow", PICTURE, filterrad=[1e9]), "filterrad"),
        (_add_call("imshow", PICTURE, filterrad=[["1e9"]]), "filterrad"),
        (_add_call("plot", POINTS, marker="o", markersize="1e6"), "markersize"),
        (_add_call("plot", POINTS, linewidth="1e9"), "linewidth"),
        (_add_call("plot", POINTS, dashes=["1e-9", "1e-9"]), "dashes"),
        (_add_call("text", [0.5, 0.5, "abc"], fontsize="9000"), "fontsize"),
        (_add_call("boxplot", [SIGNAL], bootstrap="1000000000"), "bootstrap"),
        (_add_call("boxplot", [SIGNAL], bootstrap="100000"), "bootstrap"),
        (_add_call("hist", [SIGNAL], bins="1000000000"), "bins"),
        (_add_call("scatter", [[1], [1]], s=[["1e12"]]), "'s'"),
        (_add_setting("lines.markersize", "1e6"), "lines.markersize"),
        (_add_setting("xtick.minor.ndivs", "100000000"), "xtick.minor.ndivs"),
        (_add_setting("hist.bins", "1000000000"), "hist.bins"),
        (_add_setting("font.size", "20000"), "font.size"),
        (_add_setting("axes.prop_cycle", {"__cycler__": {"lw": ["1e9"]}}), "lw"),
    ],
)
def test_a_number_written_as_a_text_has_the_same_range(project, change, told):
    # Arrange
    path = project(change)
    # Act
    answer = message(path)
    # Assert
    assert f"{told}" in answer and "set to" in answer


@pytest.mark.parametrize(
    "change",
    [
        _add_call("pie", [[1, 2]], autopct="%.1000f"),
        _add_call("pie", [[1, 2]], autopct="%.99999999f"),
        _add_call("pie", [[1, 2]], autopct="%999999999d"),
        _add_call("pie", [[1, 2], None, None, None, "%.99999999f"]),
        _add_call("sns.heatmap", [], data=[[1, 2]], annot=True, fmt=".999999999f"),
        _add_call("sns.heatmap", [], data=[[1, 2]], annot=True, fmt="{:>9999999}"),
        _add_setting("date.autoformatter.day", "%999999999Y"),
    ],
)
def test_a_format_that_writes_a_number_very_wide_is_refused(project, change):
    # Arrange
    path = project(change)
    # Act
    answer = message(path)
    # Assert
    assert "width and a precision from 0 to 100" in answer


@pytest.mark.parametrize(
    "name, value",
    [
        ("autopct", "%1.1f%%"),
        ("autopct", "%.0f%% in 2026"),
        ("fmt", "o--"),
        ("fmt", "C2024"),
        ("fmt", ".2f"),
        ("fmt", "{:,.1f} kWh in 2026"),
        ("fmt", "%d"),
        ("format", "%Y-%m-%d"),
        ("labels", "2026"),
        ("bins", "auto"),
        ("fontsize", "xx-large"),
        ("order", ["1000001", "1000002"]),
        ("label", "1e9"),
    ],
)
def test_words_and_ordinary_formats_pass(in_a_host, name, value):
    # Arrange
    # Act
    refused = check_argument(name, value)
    # Assert
    assert refused is None


def test_a_text_made_by_a_function_has_a_length_too(in_a_host):
    # Arrange
    fig, ax = fr.subplots()
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="30,000 letters"):
        ax.ax.pie([1, 2], autopct=lambda share: "a" * 30_000)


@pytest.mark.parametrize("length", [1e9, "1e9"])
def test_tick_marks_have_a_length(in_a_host, length):
    # Arrange
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="'length' set to 1e.09.*0 to 100,000"):
        check_call("tick_params", [], {"length": length})


def test_long_tick_marks_up_to_the_range_pass(in_a_host):
    # Arrange
    settings = {"length": 100_000, "width": 2, "pad": 1e6}
    # Act
    refused = check_call("tick_params", [], settings)
    # Assert
    assert refused is None


# EOF
