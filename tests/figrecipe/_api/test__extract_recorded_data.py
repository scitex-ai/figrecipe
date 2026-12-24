"""The numbers of a saved chart can be read back, whatever the kind of plot."""

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest

import figrecipe as fr


@pytest.fixture(params=["csv", "inline"])
def extracted(request, tmp_path):
    def of(draw):
        fig, ax = fr.subplots()
        draw(ax)
        path = tmp_path / "chart.png"
        fr.save(
            fig, path, data_format=request.param, validate=False, verbose=False
        )
        return fr.extract_data(path.with_suffix(".yaml"))

    return of


CASES = {
    "plot": (lambda ax: ax.plot([1, 2, 3], [4, 0, 7], id="a"), {"x", "y"}),
    "bar": (lambda ax: ax.bar([1, 2, 3], [4, 0, 7], id="a"), {"x", "height"}),
    "barh": (lambda ax: ax.barh([1, 2, 3], [4, 0, 7], id="a"), {"y", "width"}),
    "step": (lambda ax: ax.step([1, 2, 3], [4, 0, 7], id="a"), {"x", "y"}),
}


@pytest.mark.parametrize("kind", CASES)
def test_the_arguments_have_their_names(extracted, kind):
    # Arrange
    draw, names = CASES[kind]
    # Act
    data = extracted(draw)["a"]
    # Assert
    assert names <= set(data)


@pytest.mark.parametrize("kind", CASES)
def test_the_numbers_are_the_drawn_ones(extracted, kind):
    # Arrange
    draw, _ = CASES[kind]
    # Act
    data = extracted(draw)["a"]
    # Assert
    assert [4, 0, 7] in [list(np.ravel(value)) for value in data.values()]


@pytest.mark.parametrize("group", [list, np.array])
def test_groups_of_different_length_stay_apart(extracted, group):
    # Arrange
    groups = [group([1, 2, 3]), group([4, 5])]
    # Act
    data = extracted(lambda ax: ax.boxplot(groups, id="a"))["a"]
    # Assert
    assert [1, 2, 3] in [list(g) for v in data.values() for g in v]


def test_names_of_different_length_are_one_column(extracted):
    # Arrange
    names = ["May", "June", "September"]
    # Act
    data = extracted(lambda ax: ax.barh(names, [4, 0, 7], id="a"))["a"]
    # Assert
    assert [str(name) for name in data["y"]] == names
