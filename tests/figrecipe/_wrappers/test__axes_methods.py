"""Smoke import mirror for figrecipe._wrappers._axes_methods.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__wrappers__axes_methods_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._wrappers._axes_methods"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize("method", ["twinx", "twiny"])
def test_twin_axis_warns_about_recipe_and_can_export_an_image(tmp_path, method):
    # Arrange
    import warnings

    import matplotlib.pyplot as plt

    import figrecipe as fr

    fig, ax = fr.subplots()
    target = tmp_path / "twin.png"
    try:
        ax.plot([0, 1], [0, 1])
        # Act
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", UserWarning)
            twin = getattr(ax, method)()
        twin.plot([0, 1], [2, 3])
        image, recipe, _ = fr.save(fig, target, save_recipe=False)

        # Assert
        warned_about_recipe = any(
            issubclass(item.category, UserWarning)
            and all(
                word in str(item.message)
                for word in (method, "recipes", "save_recipe=False")
            )
            for item in caught
        )
        assert (
            warned_about_recipe,
            image == target and image.is_file(),
            recipe,
            target.with_suffix(".yaml").exists(),
        ) == (True, True, None, False)
    finally:
        plt.close(fig.fig)
