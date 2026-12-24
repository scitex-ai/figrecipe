"""One colour for a scatter, however many points it has."""

import matplotlib.pyplot as plt
import pytest

import figrecipe as fr


@pytest.mark.parametrize("points", [2, 3, 4])
def test_a_named_colour_is_the_colour_of_every_point(points):
    # Arrange
    fig, ax = fr.subplots()
    xs = list(range(points))
    # Act
    by_c = ax.scatter(xs, xs, c="red").get_facecolors()[:, :3].round(2).tolist()
    by_color = ax.scatter(xs, xs, color="red").get_facecolors()[:, :3].round(2).tolist()
    plt.close(fig._fig)
    # Assert
    assert by_c == by_color


# EOF
