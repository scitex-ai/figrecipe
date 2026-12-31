"""Standalone diagram conversion into the figure recipe schema."""

import pytest

from figrecipe._serializer._diagram_recipe import convert_diagram_to_figure_recipe


def test_conversion_keeps_diagram_bounds_and_font_configuration():
    # Arrange
    diagram = {"xlim": [-25.4, 25.4], "ylim": [0, 25.4]}
    font = {"size": 10}
    standalone = {"diagram": diagram, "dpi": 150, "font_config": font}

    # Act
    recipe = convert_diagram_to_figure_recipe(standalone)

    # Assert
    figure = recipe["figure"]
    call = recipe["axes"]["ax_0_0"]["calls"][0]
    assert (figure["figsize"], figure["dpi"], call["function"], call["kwargs"]) == (
        pytest.approx([2, 1]),
        150,
        "diagram",
        {"diagram_data": diagram, "font_config": font},
    )
