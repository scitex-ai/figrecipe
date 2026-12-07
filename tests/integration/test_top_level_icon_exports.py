"""The diagram icon helpers are reachable as ``fr.<name>``, same objects as in figrecipe.diagram."""

import pytest

NAMES = [
    "use_fontawesome",
    "fontawesome_attribution",
    "register_icon_pack",
    "list_icons",
    "icon_credits",
    "render_icon_previews",
]


@pytest.mark.parametrize("name", NAMES)
def test_icon_helper_is_a_top_level_attribute(name):
    # Arrange
    import figrecipe as fr
    import figrecipe.diagram as frd

    # Act
    top = getattr(fr, name)
    # Assert
    assert top is getattr(frd, name)


@pytest.mark.parametrize("name", NAMES)
def test_icon_helper_is_listed_in_dunder_all(name):
    # Arrange
    import figrecipe as fr

    # Act
    exported = fr.__all__
    # Assert
    assert name in exported
