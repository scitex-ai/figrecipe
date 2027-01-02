"""A figure written into the staging folder of ``stx.io.save`` is not its output."""

import pytest

from figrecipe._serializer._clew import _is_staged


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
