"""A figure written into the staging folder of ``stx.io.save`` is not its output."""

from pathlib import Path

import pytest

from figrecipe._serializer._clew import _final_place, _is_staged


@pytest.mark.parametrize(
    "path, staged",
    [
        ("results/.figrecipe-ab12/figure.png", True),
        ("results/.figrecipe-ab12/figure_data/x.csv", True),
        ("results/figure.png", False),
        ("results/.figrecipe-notes.png", False),
    ],
)
def test_only_files_inside_the_staging_folder_are_staged(path, staged):
    # Arrange
    place = path
    # Act
    answer = _is_staged(place)
    # Assert
    assert answer is staged


def test_the_final_place_leaves_out_only_the_innermost_staging_folder():
    # Arrange
    staged = Path("/work/.figrecipe-mine/.figrecipe-5__swzad/fig.yaml")
    # Act
    place = _final_place(staged)
    # Assert
    assert place == Path("/work/.figrecipe-mine/fig.yaml")

