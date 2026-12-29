"""Smoke import mirror for figrecipe._reproducer._violin.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._reproducer import reproduce_from_record
from figrecipe._reproducer._violin import _decode_dataset


def test_import__reproducer__violin_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._reproducer._violin"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture(params=["SCITEX", "MATPLOTLIB"])
def violin_axes(request):
    fr.load_style(request.param)
    return fr.subplots()


def _body_centers(axes):
    centers = []
    for body in axes.collections:
        vertices = body.get_paths()[0].vertices
        centers.append((vertices.min(axis=0) + vertices.max(axis=0)) / 2)
    return np.asarray(centers)


@pytest.mark.parametrize("positions", [None, [2, 5]])
def test_violinplot_draws_numpy_columns(violin_axes, positions):
    # Arrange
    _, axes = violin_axes
    dataset = np.array([[1, 100], [2, 110], [3, 120]])
    first, second = [1, 2] if positions is None else positions
    # Act
    axes.violinplot(dataset, positions=positions, inner="none")
    # Assert
    assert _body_centers(axes) == pytest.approx(np.array([(first, 2), (second, 110)]))


def test_violinplot_reproduces_column_groups_from_live_record(violin_axes):
    # Arrange
    figure, axes = violin_axes
    axes.violinplot(np.array([[1, 100], [2, 110], [3, 120]]), inner="none")
    # Act
    _, replayed = reproduce_from_record(figure.record)
    # Assert
    assert _body_centers(replayed) == pytest.approx(np.array([(1, 2), (2, 110)]))


@pytest.mark.parametrize(
    ("data_format", "csv_format"),
    [
        ("csv", "separate"),
        ("csv", "single"),
        ("npz", "separate"),
        ("inline", "separate"),
    ],
)
def test_violinplot_reproduces_column_groups_from_saved_recipe(
    violin_axes, tmp_path, data_format, csv_format
):
    # Arrange
    figure, axes = violin_axes
    axes.violinplot(np.array([[1, 100], [2, 110], [3, 120]]), inner="none")
    recipe = tmp_path / "violin.yaml"
    figure.save_recipe(recipe, data_format=data_format, csv_format=csv_format)
    # Act
    _, replayed = fr.reproduce(recipe)
    # Assert
    assert _body_centers(replayed) == pytest.approx(np.array([(1, 2), (2, 110)]))


def test_violinplot_reproduces_groups_after_single_csv_conversion(
    violin_axes, tmp_path
):
    # Arrange
    figure, axes = violin_axes
    axes.violinplot(np.array([[1, 100], [2, 110], [3, 120]]), inner="none")
    fr.save(figure, tmp_path / "single.png", csv_format="single")
    replayed, _ = fr.reproduce(tmp_path / "single.yaml")
    # Act
    fr.save(replayed, tmp_path / "converted.png")
    _, converted = fr.reproduce(tmp_path / "converted.yaml")
    # Assert
    assert _body_centers(converted) == pytest.approx(np.array([(1, 2), (2, 110)]))


@pytest.mark.parametrize("csv_format", ["separate", "single"])
def test_violinplot_reproduces_ragged_groups_from_csv(
    violin_axes, tmp_path, csv_format
):
    # Arrange
    figure, axes = violin_axes
    axes.violinplot([np.array([1, 2, 3]), np.array([100, 110, 120, 130])], inner="none")
    recipe = tmp_path / "ragged.yaml"
    figure.save_recipe(recipe, csv_format=csv_format)
    # Act
    _, replayed = fr.reproduce(recipe)
    # Assert
    assert _body_centers(replayed) == pytest.approx(np.array([(1, 2), (2, 115)]))


def test_violin_decoder_rejects_negative_group_sizes():
    # Arrange
    metadata = {"_is_array_list": True, "_array_lengths": [4, -1]}
    # Act
    with pytest.raises(ValueError, match="nonnegative integers"):
        # Assert
        _decode_dataset(np.array([1, 2, 3]), metadata)


def test_violinplot_replays_rows_from_existing_styled_recipe(tmp_path):
    # Arrange
    recipe = tmp_path / "legacy-violin.yaml"
    recipe.write_text(
        """figrecipe: '1.0'
axes:
  ax_0_0:
    calls:
      - id: violinplot_000
        function: violinplot
        args:
          - name: dataset
            data: [[1, 100], [2, 110], [3, 120]]
            dtype: int64
        kwargs:
          inner: none
          kde_extend: true
"""
    )
    # Act
    _, replayed = fr.reproduce(recipe)
    # Assert
    assert _body_centers(replayed) == pytest.approx(
        np.array([(1, 50.5), (2, 56), (3, 61.5)])
    )
