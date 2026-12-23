"""A program of a host saves its figures where it wants to, and only there."""

import os
from pathlib import Path

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal

from ._recipes import in_a_host  # noqa: F401  (a fixture)

VALUES = {
    "numbers": ([0, 1, 2, 3], [1, 3, 2, 5]),
    "floats": (np.linspace(0, 1, 13), np.linspace(2, 1, 13) ** 2),
    "with a gap": ([0, 1, 2, 3], [1.0, float("nan"), 2.0, 5.0]),
    "words": (["a", "b", "c"], [3, 1, 2]),
    "days": (np.array(["2026-01-01", "2026-02-01"], dtype="datetime64[D]"), [1, 2]),
}


def _figure(x, y):
    fig, ax = fr.subplots()
    ax.plot(x, y, id="line")
    return fig


@pytest.fixture(params=["alone", "in a host"])
def place(request):
    """The two places a program runs in."""
    if request.param == "in a host":
        request.getfixturevalue("in_a_host")
    return request.param


@pytest.mark.parametrize("data_format", ["csv", "npz", "inline"])
@pytest.mark.parametrize("name", VALUES)
def test_a_saved_figure_is_drawn_again_the_same(tmp_path, place, data_format, name):
    """``fr.save`` draws the recipe again and compares the two pictures."""
    # Arrange
    fig = _figure(*VALUES[name])
    # Act
    *_, checked = fr.save(  # stx-allow: STX-FM019
        fig, tmp_path / "new" / "plot.png", data_format=data_format, verbose=False
    )
    # Assert
    assert checked.valid is True


def test_inline_data_stands_in_the_recipe_and_comes_back(tmp_path):
    # Arrange
    fig = _figure([0, 1, 2], [5, 7, 6])
    fr.save(  # stx-allow: STX-FM019
        fig, tmp_path / "plot.png", data_format="inline", verbose=False
    )
    # Act
    again, _ = fr.reproduce(tmp_path / "plot.yaml")
    # Assert
    assert list(again.fig.axes[0].lines[0].get_ydata()) == [5, 7, 6]


@pytest.mark.parametrize("save", ["save", "savefig", "save_recipe"])
def test_every_way_to_save_tells_the_name_it_was_given(tmp_path, in_a_host, save):  # noqa: F811
    # Arrange
    (tmp_path / "real").mkdir()
    (tmp_path / "linked").symlink_to("real")
    fig, path = _figure([0, 1], [1, 2]), tmp_path / "linked" / "plot.yaml"
    ways = {
        "save": lambda: fr.save(fig, path, verbose=False)[1],  # stx-allow: STX-FM019
        "savefig": lambda: fig.savefig(path, verbose=False)[1],
        "save_recipe": lambda: fig.save_recipe(path),
    }
    # Act
    told = ways[save]()
    # Assert
    assert (told, (tmp_path / "real" / "plot.yaml").is_file()) == (path, True)


def test_a_name_relative_to_the_working_folder_is_kept(tmp_path, in_a_host):  # noqa: F811
    # Arrange
    before = os.getcwd()
    os.chdir(tmp_path)
    # Act
    try:
        image, *_ = fr.save(  # stx-allow: STX-FM019
            _figure([0, 1], [1, 2]), "figures/plot.png", verbose=False
        )
    finally:
        os.chdir(before)
    # Assert
    assert (image, (tmp_path / "figures/plot.png").is_file()) == (
        Path("figures/plot.png"),
        True,
    )


def test_nothing_is_written_through_a_link_beside_it(tmp_path, in_a_host):  # noqa: F811
    # Arrange
    outside = tmp_path / "outside"
    outside.mkdir()
    folder = tmp_path / "figures"
    folder.mkdir()
    (folder / "plot_data").symlink_to(outside)
    # Act
    with pytest.raises(HostRefusal):
        fr.save(  # stx-allow: STX-FM019
            _figure(np.arange(500), np.arange(500)), folder / "plot.png", verbose=False
        )
    # Assert
    assert list(outside.iterdir()) == []
