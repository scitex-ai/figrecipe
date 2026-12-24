"""x given as text in a declarative spec: dates, labels, numbers as text."""

import matplotlib.dates as mdates
import pytest

from figrecipe._api._plot import create_figure_from_spec


def draw(spec, width_mm=40):
    """The matplotlib axes of a real one-axes spec, drawn once."""
    figure = {"width_mm": width_mm, "height_mm": 28, "style": "SCITEX"}
    ax = create_figure_from_spec({"figure": figure, **spec})["axes"]
    ax._ax.figure.canvas.draw()
    return ax._ax


def line(x, **more):
    return {"plots": [{"type": "line", "x": x, "y": list(range(len(x)))}], **more}


def label_texts(mpl_ax):
    return [t.get_text() for t in mpl_ax.get_xticklabels()]


def test_dates_sit_at_their_true_time():
    # Arrange
    x = ["2025-01-01", "2025-01-02", "2025-06-01"]
    # Act
    ax = draw(line(x))
    # Assert
    drawn = mdates.date2num(ax.lines[0].get_xdata())
    assert list(drawn - drawn[0]) == [0, 1, 151]


def test_dates_out_of_order_keep_the_given_order():
    # Arrange
    x = ["2025-12", "2025-10", "2025-11"]
    # Act
    ax = draw(line(x))
    # Assert
    assert [str(d)[:7] for d in ax.lines[0].get_xdata()] == x


@pytest.mark.parametrize("x", [["C", "A", "B"], ["001", "002", "010"]])
def test_labels_keep_their_text_and_order(x):
    # Arrange
    spec = line(x)
    # Act
    ax = draw(spec)
    # Assert
    assert label_texts(ax) == x


def test_fiscal_years_are_labels_not_months():
    # Arrange
    x = ["2023-24", "2024-25"]
    # Act
    ax = draw(line(x))
    # Assert
    assert list(ax.lines[0].get_xdata(orig=False)) == [0, 1]


def test_numbers_written_as_text_keep_their_value():
    # Arrange
    x = ["1", "2", "10"]
    # Act
    ax = draw(line(x))
    # Assert
    assert list(ax.lines[0].get_xdata()) == [1, 2, 10]


def test_long_names_are_turned_rather_than_left_out():
    # Arrange
    x = ["Control", "Treatment one", "Treatment two", "Washout"]
    # Act
    ax = draw(line(x))
    # Assert
    turned = [(t.get_text(), t.get_rotation()) for t in ax.get_xticklabels()]
    assert turned == [(name, 45) for name in x]


def test_leaving_names_out_warns():
    # Arrange
    spec = line([f"Long sample name {i}" for i in range(40)])
    # Act
    # Assert
    with pytest.warns(UserWarning, match="of 40 x labels fit"):
        draw(spec)


@pytest.mark.parametrize("width_mm", [40, 80, 160])
def test_date_labels_never_overlap(width_mm):
    # Arrange
    x = [f"{y}-{m:02d}" for y in range(2020, 2026) for m in range(1, 13)]
    # Act
    ax = draw(line(x), width_mm)
    # Assert
    boxes = [t.get_window_extent() for t in ax.get_xticklabels()]
    assert all(a.x1 < b.x0 for a, b in zip(boxes, boxes[1:]))


def test_bar_and_line_share_the_same_months():
    # Arrange
    x = ["2025-10", "2025-11", "2025-12"]
    bars = {"type": "bar", "x": x, "y": [1, 2, 3]}
    # Act
    ax = draw({"plots": [bars, *line(x)["plots"]]}, 80)
    # Assert
    centres = [p.get_x() + p.get_width() / 2 for p in ax.patches]
    assert list(ax.lines[0].get_xdata(orig=False)) == pytest.approx(centres)


def test_scatter_may_repeat_a_label():
    # Arrange
    plot = {"type": "scatter", "x": ["A", "A", "B"], "y": [1, 2, 3]}
    # Act
    ax = draw({"plots": [plot]})
    # Assert
    assert list(ax.collections[0].get_offsets()[:, 0]) == [0, 0, 1]


AB = line(["A", "B"])["plots"]
OCT_NOV = line(["2025-10", "2025-11"])["plots"]


@pytest.mark.parametrize(
    "spec, message",
    [
        (line(["10月", "11月", "10月"]), "repeats a label"),
        (line(["2025-10", None]), "no value at position 2"),
        (line(["2025-10", "2025-11"], xlim=[0, 1]), "x holds dates"),
        (line(["A", "B"], xlim=["A", "Z"]), "'Z' is not on the x axis"),
        ({"plots": AB + OCT_NOV}, "labels in one plot and dates in another"),
        ({"plots": OCT_NOV + line([1, 2])["plots"]}, "dates in one plot and plain"),
        (
            {"plots": [{**AB[0], "type": "errorbar", "xerr": 1}]},
            "xerr needs a numeric x",
        ),
        (
            {"plots": [{"type": "stackplot", "x": ["A", "B"], "y": [[1, 2], [1]]}]},
            r"y\[1\] has 1",
        ),
    ],
)
def test_ambiguous_x_is_refused(spec, message):
    # Arrange
    # Act
    # Assert
    with pytest.raises(ValueError, match=message):
        draw(spec)


def test_brackets_notes_and_ticks_survive_the_recipe(tmp_path):
    # Arrange
    import figrecipe as fr

    spec = line(
        ["2025-10", "2025-11", "2025-12"],
        stat_annotations=[{"x1": "2025-10", "x2": "2025-12", "text": "n.s."}],
        annotations=[{"text": "note", "xy": ["2025-11", 1]}],
        xticks={"positions": ["2025-11"], "labels": ["Nov"]},
    )
    result = create_figure_from_spec(spec, tmp_path / "f.png", save_recipe=True)
    # Act
    _, ax = fr.reproduce(result["recipe_path"])
    # Assert
    drawn = {t.get_text() for t in [*ax._ax.texts, *ax._ax.get_xticklabels()]}
    assert drawn == {"n.s.", "note", "Nov"}


def logarithmic(kind, x):
    return {"plots": [{"type": kind, "x": x, "y": [10, 100, 1000]}]}


@pytest.mark.parametrize("kind", ["semilogx", "loglog"])
@pytest.mark.parametrize("x", [["4月", "5月", "6月"], ["2025-10", "2025-11", "2025-12"]])
def test_names_and_dates_have_no_place_on_a_logarithmic_x(kind, x):
    # Arrange
    spec = logarithmic(kind, x)
    # Act
    with pytest.raises(ValueError) as refused:
        draw(spec)
    # Assert
    assert "logarithmic x axis needs numbers" in str(refused.value)


@pytest.mark.parametrize("kind", ["semilogx", "loglog"])
@pytest.mark.parametrize("x", [["1", "10", "100"], [1, 10, 100]])
def test_numbers_are_drawn_on_a_logarithmic_x(kind, x):
    # Arrange
    spec = logarithmic(kind, x)
    # Act
    ax = draw(spec)
    # Assert
    assert list(ax.lines[0].get_xdata()) == [1, 10, 100]


def test_names_go_with_a_logarithmic_y():
    # Arrange
    spec = logarithmic("semilogy", ["4月", "5月", "6月"])
    # Act
    ax = draw(spec)
    # Assert
    assert list(ax.lines[0].get_xdata(orig=False)) == [0, 1, 2]
