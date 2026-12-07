"""Diagram outlines and arrows take their widths from the active style."""

import pytest


def _render():
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    import figrecipe as fr
    from figrecipe.diagram import Diagram

    fr.load_style("SCITEX")
    d = Diagram(width_mm=100, height_mm=50)
    d.add_box("a", "A", x_mm=25, y_mm=20, width_mm=20, height_mm=12)
    d.add_box("b", "B", x_mm=75, y_mm=20, width_mm=20, height_mm=12)
    d.add_container("c", title="Group", children=["a", "b"])
    d.add_arrow("a", "b")
    fig, ax = d.render(validate=False)
    widths = {
        "box": [p.get_linewidth() for p in ax.patches if isinstance(p, FancyBboxPatch)],
        "arrow": [
            p.get_linewidth() for p in ax.patches if isinstance(p, FancyArrowPatch)
        ],
    }
    plt.close(fig)
    return widths


MM_TO_PT = 72 / 25.4


def test_box_and_container_outlines_use_the_axes_thickness():
    # Arrange: SCITEX axes thickness 0.2 mm
    expected = 0.2 * MM_TO_PT
    # Act
    widths = _render()["box"]
    # Assert
    assert len(widths) == 3 and all(w == pytest.approx(expected) for w in widths)


def test_arrows_use_the_data_line_width():
    # Arrange: SCITEX ordinary data lines 0.25 mm
    expected = 0.25 * MM_TO_PT
    # Act
    widths = _render()["arrow"]
    # Assert
    assert widths == [pytest.approx(expected)]


def test_explicit_arrow_width_still_wins():
    # Arrange
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch

    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=100, height_mm=50)
    d.add_box("a", "A", x_mm=25, y_mm=25, width_mm=20, height_mm=12)
    d.add_box("b", "B", x_mm=75, y_mm=25, width_mm=20, height_mm=12)
    d.add_arrow("a", "b", linewidth_mm=0.5)
    # Act
    fig, ax = d.render(validate=False)
    (arrow,) = [p for p in ax.patches if isinstance(p, FancyArrowPatch)]
    width = arrow.get_linewidth()
    plt.close(fig)
    # Assert
    assert width == pytest.approx(0.5 * MM_TO_PT)
