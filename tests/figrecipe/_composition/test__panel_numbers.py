"""The letters of a composed figure follow the layout and the page.

Every source carries its name in its title, so a letter can be compared with
the panel it is printed on. The right letters are written out by hand.
"""

import warnings

import figrecipe as fr
import pytest
from figrecipe._composition._panel_numbers import reading_order

SIZE = {"size_mm": (80, 55)}


@pytest.fixture
def recipes(tmp_path):
    """Recipe paths by name; the title and the caption of each say its name."""
    folder = tmp_path
    paths = {}
    for name in "ABCD":
        fig, ax = fr.subplots()
        ax.plot([1, 2, 3], [1, 2, 3])
        ax.set_title(name)
        fig.record.caption = f"about {name}"
        fr.save(fig, folder / f"{name}.png", validate=False, verbose=False)
        paths[name] = str(folder / f"{name}.yaml")
    return paths


def compose(**kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the empty cell is announced
        fig, _ = fr.compose(panel_labels=True, **kwargs)
    return fig


def letters(fig):
    """{name of the source: letter printed on it}; "" is a blank cell."""
    return {
        ax.get_title(): "".join(t.get_text() for t in ax.texts) for ax in fig.fig.axes
    }


def caption_letters(fig):
    """{name of the source: letter in front of its panel caption}."""
    texts = [t.get_text() for t in fig.fig.texts]
    return {t[-1]: t[1] for t in texts if "about" in t}


def tiled(recipes, layout, **kwargs):
    names = [name for row in layout for name in row]
    return compose(layout=layout, sources={n: recipes[n] for n in names}, **kwargs)


def right_panel_first(recipes):
    return {
        recipes["B"]: {"xy_mm": (90, 0), **SIZE},
        recipes["A"]: {"xy_mm": (0, 0), **SIZE},
    }


def test_a_layout_in_order_is_lettered_in_order(recipes):
    # Arrange
    layout = [["A", "B"]]
    # Act
    fig = tiled(recipes, layout)
    # Assert
    assert letters(fig) == {"A": "A", "B": "B"}


def test_a_layout_in_another_order_prints_its_own_names(recipes):
    # Arrange
    layout = [["B", "A"], ["C", "D"]]
    # Act
    fig = tiled(recipes, layout)
    # Assert
    assert letters(fig) == {"A": "A", "B": "B", "C": "C", "D": "D"}


def test_names_of_a_layout_take_the_asked_style(recipes):
    # Arrange
    layout = [["B", "A"]]
    # Act
    fig = tiled(recipes, layout, label_style="lowercase")
    # Assert
    assert letters(fig) == {"B": "b", "A": "a"}


def test_a_layout_named_in_words_is_counted_in_reading_order(recipes):
    # Arrange
    sources = {"right": recipes["A"], "left": recipes["B"]}
    # Act
    fig = compose(layout=[["left", "right"]], sources=sources)
    # Assert
    assert letters(fig) == {"B": "A", "A": "B"}


def test_panels_in_mm_given_in_order_are_lettered_from_the_left(recipes):
    # Arrange
    sources = dict(reversed(right_panel_first(recipes).items()))
    # Act
    fig = compose(canvas_size_mm=(180, 60), sources=sources)
    # Assert
    assert letters(fig) == {"A": "A", "B": "B"}


def test_panels_in_mm_given_right_one_first_are_lettered_from_the_left(recipes):
    # Arrange
    sources = right_panel_first(recipes)
    # Act
    fig = compose(canvas_size_mm=(180, 60), sources=sources)
    # Assert
    assert letters(fig) == {"A": "A", "B": "B"}


def test_an_empty_grid_cell_uses_up_no_letter(recipes):
    # Arrange
    sources = {(0, 0): recipes["A"], (0, 2): recipes["B"]}
    # Act
    fig = compose(layout=(1, 3), sources=sources)
    # Assert
    assert letters(fig) == {"A": "A", "": "", "B": "B"}


def test_a_full_grid_is_lettered_row_by_row(recipes):
    # Arrange
    cells = {(1, 1): "D", (0, 1): "B", (1, 0): "C", (0, 0): "A"}
    # Act
    fig = compose(layout=(2, 2), sources={c: recipes[n] for c, n in cells.items()})
    # Assert
    assert letters(fig) == {"A": "A", "B": "B", "C": "C", "D": "D"}


def test_panel_captions_bear_the_letters_of_the_layout(recipes):
    # Arrange
    layout = [["B", "A"]]
    # Act
    fig = tiled(recipes, layout)
    # Assert
    assert caption_letters(fig) == {"A": "A", "B": "B"}


def test_panel_captions_skip_an_empty_grid_cell(recipes):
    # Arrange
    sources = {(0, 0): recipes["A"], (0, 2): recipes["B"]}
    # Act
    fig = compose(layout=(1, 3), sources=sources)
    # Assert
    assert caption_letters(fig) == {"A": "A", "B": "B"}


def test_given_captions_go_to_the_filled_cells(recipes):
    # Arrange
    sources = {(0, 0): recipes["A"], (0, 2): recipes["B"]}
    # Act
    fig = compose(layout=(1, 3), sources=sources, panel_captions=["about A", "about B"])
    # Assert
    right = max(fig.fig.texts, key=lambda t: t.get_position()[0])
    x0, x1 = fig.fig.axes[2].get_position().intervalx
    assert x0 < right.get_position()[0] < x1


def test_the_recorded_captions_are_in_the_order_of_the_letters(recipes):
    # Arrange
    layout = [["B", "A"]]
    # Act
    fig = tiled(recipes, layout)
    # Assert
    assert fig.record.figure_panel_captions == ["about A", "about B"]


def test_the_letters_survive_save_and_reproduce(recipes, tmp_path):
    # Arrange
    fig = tiled(recipes, [["B", "A"]])
    fr.save(fig, tmp_path / "both.png", verbose=False)
    # Act
    again, _ = fr.reproduce(tmp_path / "both.yaml")
    # Assert
    assert letters(again) == {"B": "B", "A": "A"}


def test_data_files_skip_an_empty_grid_cell_like_the_letters(recipes, tmp_path):
    # Arrange
    sources = {(0, 0): recipes["A"], (0, 2): recipes["B"]}
    fig = compose(layout=(1, 3), sources=sources)
    # Act
    fr.save(fig, tmp_path / "all.png", validate=False, verbose=False)
    # Assert: only the second file of one name gets the letter in front
    names = sorted(path.name for path in (tmp_path / "all_data").glob("*_y.csv"))
    assert names == ["B_plot_000_y.csv", "plot_000_y.csv"]


@pytest.mark.parametrize(
    ("places", "order"),
    [
        # the left panel starts 2 mm lower than the right one
        ([(90, 0, 80, 55), (0, 2, 80, 55)], [1, 0]),
        # a tall panel left, two small ones right
        ([(0, 0, 80, 100), (90, 52, 80, 48), (90, 0, 80, 48)], [0, 2, 1]),
        # three small ones left, a tall panel right
        (
            [(90, 0, 80, 100), (0, 68, 80, 32), (0, 34, 80, 32), (0, 0, 80, 32)],
            [3, 0, 2, 1],
        ),
    ],
)
def test_reading_order_goes_row_by_row(places, order):
    # Arrange
    given = list(places)
    # Act
    found = reading_order(given)
    # Assert
    assert found == order


# EOF
