"""A figure caption under several panels survives save and reproduce."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

import figrecipe as fr


@pytest.mark.parametrize("shape", [(1, 1), (1, 2), (2, 2)])
def test_a_captioned_figure_is_reproduced_as_it_was_saved(tmp_path, shape):
    # Arrange
    fig, axes = fr.subplots(*shape)
    for number, ax in enumerate(np.atleast_1d(axes).ravel()):
        ax.plot([1, 2], [1, 10**number], id="line")
        ax.set_xyt("Time", "Rate", "Panel")
    fr.add_figure_caption(fig, "Some caption that says what is shown.")
    # Act
    result = fr.save(fig, tmp_path / "p.png", verbose=False)[-1]
    plt.close("all")
    # Assert
    assert result.valid, result.message


# EOF
