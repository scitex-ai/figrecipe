"""PNG previews of SVG icon folders."""

import pytest

_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    '<path d="M0 0H16V16H0Z"/></svg>'
)


@pytest.fixture
def icon_dir(tmp_path):
    src = tmp_path / "icons"
    (src / "solid").mkdir(parents=True)
    (src / "solid" / "box.svg").write_text(_ICON)
    (src / "plain.svg").write_text(_ICON)
    return src


def test_previews_are_written_next_to_each_svg(icon_dir):
    # Arrange
    from figrecipe.diagram import render_icon_previews

    # Act
    render_icon_previews(icon_dir)
    # Assert
    assert sorted(
        p.relative_to(icon_dir).as_posix() for p in icon_dir.rglob("*.png")
    ) == [
        "plain.png",
        "solid/box.png",
    ]


def test_previews_can_go_to_a_separate_folder_for_read_only_sources(icon_dir, tmp_path):
    # Arrange
    from figrecipe.diagram import render_icon_previews

    out = tmp_path / "previews"
    # Act
    render_icon_previews(icon_dir, out)
    # Assert
    assert (out / "solid" / "box.png").is_file() and not list(icon_dir.rglob("*.png"))


def test_preview_has_the_requested_pixel_size(icon_dir):
    # Arrange
    from PIL import Image

    from figrecipe.diagram import render_icon_previews

    render_icon_previews(icon_dir, size_px=64)
    # Act
    size = Image.open(icon_dir / "plain.png").size
    # Assert
    assert size == (64, 64)


def test_existing_previews_are_not_rewritten_by_default(icon_dir):
    # Arrange
    from figrecipe.diagram import render_icon_previews

    render_icon_previews(icon_dir)
    # Act
    written = render_icon_previews(icon_dir)
    # Assert
    assert written == 0
