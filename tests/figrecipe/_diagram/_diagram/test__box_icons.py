"""Icon slots in boxes: placement, text area, sizing and validation (R10/R11)."""

import uuid

import pytest

_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    '<path d="M0 0H16V16H0Z"/></svg>'
)


@pytest.fixture
def pack(tmp_path):
    from figrecipe.diagram import register_icon_pack

    (tmp_path / "server.svg").write_text(_SVG)
    name = f"slot-{uuid.uuid4().hex[:8]}@1"
    register_icon_pack(name, tmp_path)
    return name


def _render(diagram):
    import matplotlib.pyplot as plt

    fig, ax = diagram.render()
    errors = list(fig._figrecipe_validation_errors)
    plt.close(fig)
    return errors


def _box_with_icon(pack, position="left", size=6.0, width=40, height=14):
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=80, height_mm=40)
    d.add_box(
        "srv",
        "Server",
        x_mm=40,
        y_mm=20,
        width_mm=width,
        height_mm=height,
        icon=f"{pack}:server",
        icon_position=position,
        icon_size_mm=size,
    )
    return d


def test_left_slot_icon_sits_at_the_box_left_inside_the_padding(pack):
    # Arrange
    d = _box_with_icon(pack)
    # Act
    _render(d)
    icon = d._positions["srv.icon"]
    # Assert: box left 20 mm + padding 5 mm + half the 6 mm icon
    assert (icon.x_mm, icon.y_mm, icon.width_mm) == pytest.approx((28.0, 20.0, 6.0))


def test_top_slot_icon_sits_at_the_box_top(pack):
    # Arrange
    d = _box_with_icon(pack, position="top", width=30, height=26)
    # Act
    _render(d)
    icon = d._positions["srv.icon"]
    # Assert: box top 33 mm - padding 5 mm - half the icon
    assert (icon.x_mm, icon.y_mm) == pytest.approx((40.0, 25.0))


def test_text_area_leaves_out_the_slot(pack):
    # Arrange
    from figrecipe._diagram._diagram._box_icons import text_area

    d = _box_with_icon(pack)
    # Act
    area = text_area(d, "srv", d._positions["srv"])
    # Assert: 40 mm box minus 6 mm icon minus 2 mm gap
    assert (area.width_mm, area.x_mm) == pytest.approx((32.0, 44.0))


def test_box_with_a_fitting_icon_slot_validates(pack):
    # Arrange
    d = _box_with_icon(pack)
    # Act
    errors = _render(d)
    # Assert
    assert errors == []


def test_icon_slot_larger_than_the_box_fails_r11(pack):
    # Arrange
    d = _box_with_icon(pack, size=12.0, height=14)
    # Act
    errors = " ".join(_render(d))
    # Assert
    assert "R11" in errors and "does not fit" in errors


def test_auto_sized_box_grows_by_the_slot(pack):
    # Arrange
    from figrecipe.diagram import Diagram

    plain = Diagram(width_mm=120, gap_mm=6)
    plain.add_box("a", "Server")
    slotted = Diagram(width_mm=120, gap_mm=6)
    slotted.add_box("a", "Server", icon=f"{pack}:server", icon_size_mm=6.0)
    # Act
    grow = slotted._positions["a"].width_mm - plain._positions["a"].width_mm
    # Assert
    assert grow == pytest.approx(8.0)


def test_free_icon_straddling_a_box_outline_fails_r11(pack):
    # Arrange
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=80, height_mm=40)
    d.add_box("a", "A", x_mm=40, y_mm=20, width_mm=30, height_mm=14)
    d.add_icon("i", f"{pack}:server", 25, 20, width_mm=6, height_mm=6)
    # Act
    errors = " ".join(_render(d))
    # Assert
    assert "straddles the outline of 'a'" in errors


def test_text_overlapping_a_free_icon_fails_r10(pack):
    # Arrange
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=80, height_mm=40)
    d.add_box("a", "Overlapped", x_mm=40, y_mm=20, width_mm=40, height_mm=14)
    d.add_icon("i", f"{pack}:server", 40, 20, width_mm=6, height_mm=6)
    # Act
    errors = " ".join(_render(d))
    # Assert
    assert "overlaps icon 'i'" in errors


def test_box_icon_survives_a_recipe_round_trip(pack):
    # Arrange
    from figrecipe.diagram import Diagram

    d = _box_with_icon(pack)
    # Act
    restored = Diagram.from_dict(d.to_dict())
    # Assert
    assert restored._icons["srv.icon"].box == "srv"


def test_bad_icon_position_is_refused(pack):
    # Arrange
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=80, height_mm=40)
    # Act
    kwargs = {"icon": f"{pack}:server", "icon_position": "right"}
    # Assert
    with pytest.raises(ValueError, match="icon_position"):
        d.add_box("a", "A", x_mm=40, y_mm=20, width_mm=30, height_mm=14, **kwargs)


def test_default_icon_size_and_gap_come_from_the_style(pack):
    # Arrange
    import figrecipe as fr
    from figrecipe.diagram import Diagram

    fr.load_style("SCITEX")
    d = Diagram(width_mm=80, height_mm=40)
    # Act
    d.add_box(
        "a", "A", x_mm=40, y_mm=20, width_mm=40, height_mm=16, icon=f"{pack}:server"
    )
    icon = d._icons["a.icon"]
    # Assert: SCITEX diagram.icon_size_mm / icon_gap_mm
    assert (icon.size_mm, icon.gap_mm) == (8.0, 2.0)


def test_style_value_changes_the_default_icon_size(pack):
    # Arrange
    import figrecipe as fr
    from figrecipe.diagram import Diagram

    fr.load_style("SCITEX")
    fr.STYLE.diagram.icon_size_mm = 10.0
    try:
        d = Diagram(width_mm=80, height_mm=40)
        # Act
        d.add_box(
            "a", "A", x_mm=40, y_mm=20, width_mm=40, height_mm=16, icon=f"{pack}:server"
        )
        size = d._icons["a.icon"].size_mm
    finally:
        fr.load_style("SCITEX")
    # Assert
    assert size == 10.0
