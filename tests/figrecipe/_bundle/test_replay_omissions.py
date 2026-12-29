"""The spec-based bundle renderer reports features which only the recipe stores."""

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
