"""A composed figure keeps the shared scales of its source figures."""

import pytest

import figrecipe as fr
from figrecipe._composition._shared_axes import share_group


def _source(tmp_path, **share):
    """Two axes side by side whose data differ tenfold in y and in x."""
    fr.load_style("SCITEX")
    fig, axes = fr.subplots(
        ncols=2, axes_width_mm=30, axes_height_mm=30, panel_labels=False, **share
    )
    axes[0].plot([0, 1], [0, 1], id="small")
    axes[1].plot([0, 10], [5, 10], id="large")
    _img, recipe, _ = fr.save(
        fig, tmp_path / "panel.png", verbose=False, validate=False
    )
    return str(recipe)


def _compose(recipe):
    cfig, _ = fr.compose(
        sources={recipe: {"xy_mm": (0, 0), "size_mm": (80, 40)}},
        canvas_size_mm=(80, 40),
    )
    return cfig


@pytest.fixture
def shared_y(tmp_path):
    return _compose(_source(tmp_path, sharey=True))


def test_composed_axes_keep_a_shared_y_scale(shared_y):
    # Arrange
    left, right = shared_y.fig.axes[:2]
    # Act
    limits = left.get_ylim(), right.get_ylim()
    # Assert
    assert limits[0] == limits[1]


def test_shared_y_scale_covers_the_data_of_both_axes(shared_y):
    # Arrange
    left = shared_y.fig.axes[0]
    # Act
    lo, hi = left.get_ylim()
    # Assert
    assert lo <= 0 and hi >= 10


def test_axes_that_share_y_only_keep_their_own_x_scale(shared_y):
    # Arrange
    left, right = shared_y.fig.axes[:2]
    # Act
    limits = left.get_xlim(), right.get_xlim()
    # Assert
    assert limits[0] != limits[1]


def test_composed_axes_keep_a_shared_x_scale(tmp_path):
    # Arrange
    cfig = _compose(_source(tmp_path, sharex=True))
    # Act
    left, right = cfig.fig.axes[:2]
    # Assert
    assert left.get_xlim() == right.get_xlim()


def test_axes_without_sharing_stay_independent(tmp_path):
    # Arrange
    cfig = _compose(_source(tmp_path))
    # Act
    left, right = cfig.fig.axes[:2]
    # Assert
    assert left.get_ylim() != right.get_ylim()


def test_reproduced_composition_keeps_the_shared_scale(shared_y, tmp_path):
    # Arrange
    _img, recipe, _ = fr.save(
        shared_y, tmp_path / "composed.png", verbose=False, validate=False
    )
    # Act
    fig, _axes = fr.reproduce(recipe)
    left, right = fig.fig.axes[:2]
    # Assert
    assert left.get_ylim() == right.get_ylim()


@pytest.mark.parametrize(
    "mode, key, group",
    [
        (True, "r0c1", ("all",)),
        ("all", "r0c1", ("all",)),
        ("row", "r2c1", ("row", 2)),
        ("col", "r2c1", ("col", 1)),
        (False, "r0c1", None),
        ("none", "r0c1", None),
        ("row", "inset", None),
    ],
)
def test_share_group_follows_the_subplots_modes(mode, key, group):
    # Arrange
    expected = group
    # Act
    got = share_group(mode, key)
    # Assert
    assert got == expected
