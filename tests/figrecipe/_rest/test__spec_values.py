"""Leaf checks: colours, styles, text."""

from figrecipe._rest import _spec_values as v


def _check(fn, *args):
    p = v.Problems()
    value = fn(p, "f", *args)
    return value, [e["code"] for e in p.errors]


def test_a_hex_colour_is_accepted():
    # Arrange
    # Act
    value, codes = _check(v.color, "#1f77b4")
    # Assert
    assert (value, codes) == ("#1f77b4", [])


def test_a_path_shaped_colour_is_refused():
    # Arrange
    # Act
    _, codes = _check(v.color, "../../etc/passwd")
    # Assert
    assert codes == ["invalid_color"]


def test_an_rgb_triple_is_accepted():
    # Arrange
    # Act
    value, _ = _check(v.color, [0, 0.5, 1])
    # Assert
    assert value == [0.0, 0.5, 1.0]


def test_control_characters_in_text_are_refused():
    # Arrange
    # Act
    _, codes = _check(v.text, "a\x00b")
    # Assert
    assert codes == ["invalid"]


def test_the_built_in_styles_are_names_not_paths():
    # Arrange
    # Act
    styles = v.built_in_styles()
    # Assert
    assert all(s.replace("_", "").isalpha() for s in styles)


def test_the_built_in_styles_include_scitex():
    # Arrange
    # Act
    styles = v.built_in_styles()
    # Assert
    assert "SCITEX" in styles


def test_a_bool_is_not_a_number():
    # Arrange
    # Act
    _, codes = _check(v.number, True, 0, 1)
    # Assert
    assert codes == ["type"]
