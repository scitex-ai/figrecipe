"""Smoke import mirror for figrecipe._wrappers._boxplot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""


import pytest


def test_import__wrappers__boxplot_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = 'figrecipe._wrappers._boxplot'
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_boxplot_puts_its_labels_under_the_boxes():
    # Arrange
    import figrecipe as fr

    _, ax = fr.subplots()
    # Act
    ax.boxplot([[1, 2, 3], [2, 3, 4]], labels=["A", "B"])
    # Assert
    assert [label.get_text() for label in ax._ax.get_xticklabels()] == ["A", "B"]
