"""Diagram recipes are plain YAML (numpy coordinates included)."""

import uuid

import numpy as np
import pytest
import yaml

_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    '<path d="M0 0H16V16H0Z"/></svg>'
)


@pytest.fixture
def recipe(tmp_path):
    """Save a diagram whose icon and box use numpy coordinates."""
    from figrecipe.diagram import Diagram, register_icon_pack

    (tmp_path / "server.svg").write_text(_SVG)
    pack = f"yaml-{uuid.uuid4().hex[:8]}@1"
    register_icon_pack(pack, tmp_path, attribution="Icons: test (CC BY 4.0).")
    d = Diagram(width_mm=60, height_mm=30)
    xs = np.linspace(10.0, 50.0, 2)
    d.add_icon("srv", f"{pack}:server", xs[0], np.float64(15.0), width_mm=np.float32(8))
    d.add_box("b", "B", x_mm=xs[1], y_mm=np.float64(15.0), width_mm=14, height_mm=10)
    out = d.save(tmp_path / "out" / "d.png", save_debug=False)
    return out.with_suffix(".yaml")


def test_recipe_with_numpy_coordinates_passes_safe_load(recipe):
    # Arrange
    text = recipe.read_text()
    # Act
    data = yaml.safe_load(text)
    # Assert
    assert data["diagram"]["icons"][0]["id"] == "srv"


def test_recipe_has_no_python_object_tags(recipe):
    # Arrange
    text = recipe.read_text()
    # Act
    tagged = "!!python" in text
    # Assert
    assert tagged is False


def test_icon_credits_reads_the_saved_recipe(recipe):
    # Arrange
    from figrecipe.diagram import icon_credits

    # Act
    credit = icon_credits(recipe)
    # Assert
    assert credit == "Icons: test (CC BY 4.0)."
