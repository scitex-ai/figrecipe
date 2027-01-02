"""Smoke import mirror for figrecipe._api._validate.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__api__validate_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._api._validate"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def line_recipe(tmp_path):
    import matplotlib.pyplot as plt

    import figrecipe as fr

    path = tmp_path / "line.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [1, 3], id="line")
        fig.save_recipe(path)
    finally:
        plt.close(fig.fig)
    return path


@pytest.mark.parametrize("threshold", [float("nan"), float("inf"), float("-inf"), -1])
def test_validate_rejects_non_finite_or_negative_mse_threshold(line_recipe, threshold):
    # Arrange
    import figrecipe as fr

    # Act
    # Assert
    with pytest.raises(ValueError, match="finite, non-negative MSE threshold"):
        fr.validate(line_recipe, mse_threshold=threshold)


@pytest.mark.parametrize("threshold", [0, 10**400], ids=["zero", "large-int"])
def test_validate_accepts_finite_non_negative_mse_threshold(line_recipe, threshold):
    # Arrange
    import figrecipe as fr

    # Act
    result = fr.validate(line_recipe, mse_threshold=threshold)

    # Assert
    assert (result.valid, result.mse) == (True, 0.0)
