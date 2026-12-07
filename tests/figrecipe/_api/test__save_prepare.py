"""Saving into a directory that does not exist yet creates it."""

import pytest


def _figure():
    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1])
    return fig


@pytest.mark.parametrize("name", ["fig.png", "fig.pdf", "fig.svg"])
def test_save_writes_image_into_a_missing_directory(tmp_path, name):
    # Arrange
    import figrecipe as fr

    target = tmp_path / "new" / "nested" / name
    # Act
    image_path, _yaml, _ = fr.save(_figure(), target, verbose=False)
    # Assert
    assert image_path.is_file()


def test_save_writes_recipe_into_a_missing_directory(tmp_path):
    # Arrange
    import figrecipe as fr

    target = tmp_path / "new" / "nested" / "fig.yaml"
    # Act
    _image, yaml_path, _ = fr.save(_figure(), target, verbose=False)
    # Assert
    assert yaml_path.is_file()


def test_figure_savefig_writes_into_a_missing_directory(tmp_path):
    # Arrange
    target = tmp_path / "a" / "b" / "fig.png"
    # Act
    image_path, _, _ = _figure().savefig(target, save_recipe=False, verbose=False)
    # Assert
    assert image_path.is_file()


def test_diagram_save_writes_into_a_missing_directory(tmp_path):
    # Arrange
    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=40, height_mm=20)
    diagram.add_box("a", "A", x_mm=20, y_mm=10, width_mm=16, height_mm=8)
    # Act
    out = diagram.save(tmp_path / "x" / "y" / "d.png", save_debug=False)
    # Assert
    assert out.is_file()
