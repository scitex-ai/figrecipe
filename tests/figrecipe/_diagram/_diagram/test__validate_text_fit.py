"""R10: a box's own text must fit its padded inner width."""

import pytest


def _render(title, width_mm):
    import figrecipe as fr
    from figrecipe.diagram import Diagram

    fr.load_style("SCITEX")
    d = Diagram(width_mm=120, height_mm=40)
    d.add_box("a", title, x_mm=60, y_mm=20, width_mm=width_mm, height_mm=14)
    fig, ax = d.render(validate=False)
    return d, fig, ax


def test_text_running_out_of_its_own_box_sideways_is_rejected():
    # Arrange
    import matplotlib.pyplot as plt

    from figrecipe._diagram._diagram._validate_text_fit import (
        validate_text_within_own_box,
    )

    d, fig, ax = _render("A very long label that cannot fit", 20)
    # Act
    check = lambda: validate_text_within_own_box(fig, ax, d)  # noqa: E731
    # Assert
    with pytest.raises(ValueError, match="overflows the padded width of box 'a'"):
        try:
            check()
        finally:
            plt.close(fig)


def test_text_inside_its_padded_box_passes():
    # Arrange
    import matplotlib.pyplot as plt

    from figrecipe._diagram._diagram._validate_text_fit import (
        validate_text_within_own_box,
    )

    d, fig, ax = _render("Editor", 40)
    # Act
    result = validate_text_within_own_box(fig, ax, d)
    plt.close(fig)
    # Assert
    assert result is None


def test_render_marks_a_sideways_overflow_as_failed():
    # Arrange
    import matplotlib.pyplot as plt

    import figrecipe as fr
    from figrecipe.diagram import Diagram

    fr.load_style("SCITEX")
    d = Diagram(width_mm=120, height_mm=40)
    d.add_box(
        "a",
        "A very long label that cannot fit",
        x_mm=60,
        y_mm=20,
        width_mm=20,
        height_mm=14,
    )
    # Act
    fig, _ax = d.render()
    errors = " ".join(fig._figrecipe_validation_errors)
    plt.close(fig)
    # Assert
    assert "R10" in errors


class TestVisibleLineExtent:
    """A blank leading/trailing line is not part of the text's visible extent.

    TSUBAME's figures leave a blank first line in a box title so an icon
    placed with add_icon sits above the title; R10 counted that blank line
    as text and reported the icon as overlapping.
    """

    def test_a_single_line_is_unchanged(self):
        # Arrange
        from figrecipe._diagram._diagram._validate_text_fit import (
            visible_line_extent,
        )

        # Act
        extent = visible_line_extent("Title", 0, 0, 10, 4)
        # Assert
        assert extent == (0, 0, 10, 4)

    def test_a_blank_first_line_is_cut_from_the_top(self):
        # Arrange
        from figrecipe._diagram._diagram._validate_text_fit import (
            visible_line_extent,
        )

        # Act
        extent = visible_line_extent("\nTitle", 0, 0, 10, 4)
        # Assert: two lines of 2 mm, the upper one is blank
        assert extent == (0, 0, 10, 2)

    def test_on_an_inverted_axis_the_cut_is_at_the_low_end(self):
        # Arrange
        from figrecipe._diagram._diagram._validate_text_fit import (
            visible_line_extent,
        )

        # Act
        extent = visible_line_extent("\nTitle", 0, 0, 10, 4, y_up=False)
        # Assert
        assert extent == (0, 2, 10, 4)

    def test_text_lines_are_never_cut(self):
        # Arrange
        from figrecipe._diagram._diagram._validate_text_fit import (
            visible_line_extent,
        )

        # Act
        extent = visible_line_extent("Title\nSubtitle", 0, 0, 10, 4)
        # Assert
        assert extent == (0, 0, 10, 4)
