"""Old ``stx_mean_ci`` recipes with a level that new calls refuse."""

import warnings

import numpy as np
import pytest

import figrecipe as fr

SAMPLES = np.array([[1.0, 5.0], [2.0, 6.0], [6.0, 10.0]])


@pytest.fixture
def reproduce_level(tmp_path):
    """The axes of a recipe as 0.57.2 wrote it for ``perc``, and the warnings."""

    def reproduce(perc):
        fig, ax = fr.subplots()
        ax.stx_mean_ci(SAMPLES, perc=95, label="A")
        fr.save(fig, tmp_path / "old.png", verbose=False)
        recipe = tmp_path / "old.yaml"
        text = recipe.read_text()
        recipe.write_text(text.replace("perc: 95", f"perc: {perc}"))
        with warnings.catch_warnings(record=True) as heard:
            warnings.simplefilter("always")
            _, again = fr.reproduce(recipe)
        axes = getattr(again, "_ax", again)
        return axes, " ".join(str(w.message) for w in heard)

    return reproduce


@pytest.mark.parametrize("perc", [0, 100])
def test_an_old_recipe_keeps_its_line(reproduce_level, perc):
    # Arrange
    # Act
    axes, _ = reproduce_level(perc)
    # Assert
    assert list(axes.lines[0].get_ydata()) == [3.0, 7.0]


def test_an_old_recipe_with_100_keeps_the_range_of_the_samples(reproduce_level):
    # Arrange
    # Act
    axes, _ = reproduce_level(100)
    # Assert
    painted = axes.collections[0].get_paths()[0].vertices[:, 1]
    assert (painted.min(), painted.max()) == (1.0, 10.0)


@pytest.mark.parametrize("perc", [0, 100])
def test_an_old_recipe_says_that_the_band_is_no_interval(reproduce_level, perc):
    # Arrange
    # Act
    _, said = reproduce_level(perc)
    # Assert
    assert f"perc={perc} is no confidence level" in said


@pytest.mark.parametrize(
    "perc, label",
    [(0, "A ($n$=3, no CI)"), (100, "A ($n$=3, range of the samples)")],
)
def test_the_label_of_an_old_recipe_claims_no_interval(reproduce_level, perc, label):
    # Arrange
    # Act
    axes, _ = reproduce_level(perc)
    # Assert
    assert axes.lines[0].get_label() == label


# EOF
