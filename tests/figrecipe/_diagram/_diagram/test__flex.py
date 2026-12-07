"""Flex layout and container enclosure: padding is honoured on every side."""

import pytest


def test_import__diagram__diagram__flex_module():
    # Arrange
    module_path = "figrecipe._diagram._diagram._flex"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def _gaps(diagram, cid):
    """Measured clearance between a container's edges and its children."""
    c = diagram._positions[cid]
    kids = [diagram._positions[k] for k in diagram._containers[cid]["children"]]
    return {
        "left": min(k.x_mm - k.width_mm / 2 for k in kids) - (c.x_mm - c.width_mm / 2),
        "right": (c.x_mm + c.width_mm / 2) - max(k.x_mm + k.width_mm / 2 for k in kids),
        "bottom": min(k.y_mm - k.height_mm / 2 for k in kids)
        - (c.y_mm - c.height_mm / 2),
        "top": (c.y_mm + c.height_mm / 2) - max(k.y_mm + k.height_mm / 2 for k in kids),
    }


def _explicit_tight_container():
    """Children placed 2 mm from the container's sides despite 8 mm padding."""
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=140, height_mm=70)
    d.add_box("a", "Editor", x_mm=45, y_mm=30, width_mm=30, height_mm=14)
    d.add_box("b", "Agent CLI", x_mm=95, y_mm=30, width_mm=30, height_mm=14)
    d.add_container(
        "m",
        title="Researcher's machine",
        children=["a", "b"],
        x_mm=70,
        y_mm=32,
        width_mm=84,
        height_mm=34,
        container_padding_mm=8.0,
    )
    return d


def _auto_layout_container():
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=140, height_mm=70)
    d.add_box("a", "Editor")
    d.add_box("b", "Agent CLI")
    d.add_container(
        "m", title="Researcher's machine", children=["a", "b"], container_padding_mm=8.0
    )
    d.auto_layout()
    return d


def _flex_container():
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=140, gap_mm=6)
    d.add_box("a", "Editor", content=["edits code"])
    d.add_box("b", "Agent CLI", content=["runs jobs"])
    d.add_container(
        "m", title="Researcher's machine", children=["a", "b"], container_padding_mm=8.0
    )
    return d


def _rendered_gaps(build):
    import matplotlib.pyplot as plt

    diagram = build()
    fig, ax = diagram.render()
    scale = _printed_mm_per_unit(fig, ax)
    plt.close(fig)
    return {k: round(v * scale, 6) for k, v in _gaps(diagram, "m").items()}


def _printed_mm_per_unit(fig, ax):
    """Printed millimetres per diagram unit, measured through the renderer."""
    (x0, _), (x1, _) = ax.transData.transform([(0, 0), (1, 0)])
    return (x1 - x0) / fig.dpi * 25.4


@pytest.mark.parametrize(
    "build", [_explicit_tight_container, _auto_layout_container, _flex_container]
)
def test_container_padding_is_honoured_on_left_right_and_bottom(build):
    # Arrange
    sides = ("left", "right", "bottom")
    # Act
    gaps = _rendered_gaps(build)
    # Assert
    assert [gaps[s] for s in sides] == [8.0, 8.0, 8.0]


@pytest.mark.parametrize(
    "build", [_explicit_tight_container, _auto_layout_container, _flex_container]
)
def test_container_top_padding_adds_the_title_reserve(build):
    # Arrange
    expected = 8.0 + 8.0
    # Act
    gaps = _rendered_gaps(build)
    # Assert
    assert gaps["top"] == expected


def test_container_larger_than_needed_is_not_shrunk():
    # Arrange
    from figrecipe._diagram._diagram._flex import enclose_containers

    diagram = _explicit_tight_container()
    diagram._positions["m"].width_mm = 130.0
    # Act
    enclose_containers(diagram)
    # Assert
    assert diagram._positions["m"].width_mm == 130.0


def test_one_diagram_mm_prints_as_one_mm():
    # Arrange
    import matplotlib.pyplot as plt

    diagram = _explicit_tight_container()
    # Act
    fig, ax = diagram.render()
    scale = _printed_mm_per_unit(fig, ax)
    plt.close(fig)
    # Assert
    assert scale == pytest.approx(1.0, abs=1e-6)


def test_rendered_box_prints_at_its_declared_width():
    # Arrange
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=100, height_mm=40)
    d.add_box("a", "A", x_mm=50, y_mm=20, width_mm=30, height_mm=14, shape="box")
    # Act
    fig, ax = d.render()
    fig.canvas.draw()
    box = next(p for p in ax.patches if isinstance(p, FancyBboxPatch))
    width_mm = box.get_window_extent().width / fig.dpi * 25.4
    plt.close(fig)
    # Assert
    assert width_mm == pytest.approx(30.0, abs=0.5)
