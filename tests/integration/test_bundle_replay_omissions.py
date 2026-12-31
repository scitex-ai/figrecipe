"""The spec-based bundle renderer reports features which only the recipe stores."""

import numpy as np
import pytest

import figrecipe as fr


@pytest.mark.parametrize(
    "replay", [fr.reproduce_bundle, lambda p: fr.Pltz(p).reproduce()]
)
def test_bundle_replay_reports_missing_colorbar_and_inset(tmp_path, replay):
    # Arrange
    fig, ax = fr.subplots()
    dots = ax.scatter([0, 1, 2], [1, 2, 3], c=[1, 2, 3])
    fig.colorbar(dots, ax=ax)
    inset = ax.inset_axes([0.15, 0.5, 0.3, 0.3])
    inset.plot([1, 2], [2, 3])
    bundle = fr.save_bundle(fig, tmp_path / "annotated.zip", verbose=False)
    # Act
    with pytest.warns(
        UserWarning, match="spec-based bundle replay omits colorbars, insets"
    ):
        # Assert
        replay(bundle)


def test_bundle_replay_reports_missing_panel_labels(tmp_path):
    # Arrange
    panel, ax = fr.subplots()
    ax.plot([0, 1], [0, 1])
    fr.save(panel, tmp_path / "panel.png", verbose=False)
    fig, _ = fr.compose(
        sources={"A": tmp_path / "panel.yaml"}, layout=[["A"]], panel_labels=True
    )
    bundle = fr.save_bundle(fig, tmp_path / "lettered.zip", verbose=False)
    # Act
    with pytest.warns(UserWarning, match="spec-based bundle replay omits panel labels"):
        # Assert
        fr.reproduce_bundle(bundle)


@pytest.mark.parametrize("replay", [fr.reproduce, fr.reproduce_bundle])
def test_bundle_replay_preserves_image_shape_and_missing_pixel(tmp_path, replay):
    # Arrange
    values = np.array([[1.0, np.nan, 3.0], [4.0, 5.0, np.nan]])
    fig, ax = fr.subplots()
    image = ax.imshow(values)
    fig.colorbar(image, ax=ax)
    inset = ax.inset_axes([0.15, 0.5, 0.3, 0.3])
    inset.plot([1, 2], [2, 3])
    bundle = fr.save_bundle(fig, tmp_path / "image.zip", verbose=False)
    # Act
    replayed, _ = replay(bundle)
    # Assert
    assert np.array_equal(
        replayed.fig.axes[0].images[0].get_array().filled(np.nan),
        values,
        equal_nan=True,
    )


def test_bundle_spec_replay_keeps_integer_rgb_values_after_padding(tmp_path):
    # Arrange
    rgb = np.array([[[255, 128, 0], [64, 32, 16]]], dtype=np.uint8)
    fig, ax = fr.subplots()
    ax.imshow(rgb, id="rgb")
    ax.imshow(np.arange(9).reshape(3, 3), id="longer")
    bundle = fr.save_bundle(fig, tmp_path / "rgb.zip", verbose=False)
    # Act
    replayed, _ = fr.reproduce_bundle(bundle)
    # Assert
    assert np.array_equal(replayed.fig.axes[0].images[0].get_array(), rgb)
