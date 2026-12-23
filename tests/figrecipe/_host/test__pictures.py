"""Pictures and side files of a figure stay inside its project."""

import os

import figrecipe as fr
import matplotlib.pyplot as plt
import pytest
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._pictures import open_picture
from figrecipe._host._project_files import project_files


def _png(path, size=(20, 10)):
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, "red").save(path)  # stx-allow: STX-FM019
    return path


@pytest.fixture
def two_folders(tmp_path):
    """A hosted project, and a file beside it that is not part of it."""
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    project = tmp_path / "project"
    project.mkdir()
    try:
        with project_files(project):
            yield project, _png(tmp_path / "other" / "picture.png")
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})
        plt.close("all")


def _compose_told(project, picture):
    try:
        fr.compose({str(picture): {"xy_mm": (0, 0), "size_mm": (40, 20)}})
    except HostRefusal as refusal:
        return str(refusal)
    return "composed"


def test_a_picture_of_the_project_is_composed(two_folders):
    # Arrange
    project, _ = two_folders
    picture = _png(project / "own.png")
    # Act
    told = _compose_told(project, picture)
    # Assert
    assert told == "composed"


def test_a_picture_outside_the_project_is_not(two_folders):
    # Arrange
    project, picture = two_folders
    # Act
    told = _compose_told(project, picture)
    # Assert
    assert "not inside the project" in told


def test_the_automatic_layout_reads_the_project_only(two_folders):
    # Arrange
    from figrecipe._composition._layout_solver import solve_layout_to_mm

    project, picture = two_folders
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        solve_layout_to_mm([str(picture)], "horizontal")


def test_the_size_of_a_picture_outside_the_project_stays_unknown(two_folders):
    # Arrange
    from figrecipe._composition._tile import _png_size_px

    project, picture = two_folders
    # Act
    sizes = (_png_size_px(picture), _png_size_px(_png(project / "own.png")))
    # Assert
    assert sizes == (None, (20, 10))


@pytest.mark.parametrize("name", ["embedded", "linked"])
def test_an_svg_shows_what_is_inside_it(two_folders, name):
    # Arrange
    import base64

    pytest.importorskip("cairosvg")
    project, picture = two_folders
    content = base64.b64encode(picture.read_bytes()).decode()
    address = {
        "embedded": f"data:image/png;base64,{content}",
        "linked": picture.as_uri(),
    }[name]
    svg = project / "drawing.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" width="40" height="20">'
        f'<image xlink:href="{address}" width="40" height="20"/></svg>'
    )
    # Act
    try:
        with open_picture(svg) as image:
            answer = image.convert("RGB").getpixel((20, 10))
    except HostRefusal:
        answer = "refused"
    # Assert
    assert answer == {"embedded": (255, 0, 0), "linked": "refused"}[name]


@pytest.mark.parametrize("rule", ['@import "{}";', "@IMPORT url({});"])
def test_an_svg_with_an_outside_style_is_refused(two_folders, rule):
    # Arrange
    pytest.importorskip("cairosvg")
    project, picture = two_folders
    svg = project / "styled.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><style>'
        + rule.format(picture.with_suffix(".css").as_uri())
        + "</style></svg>"
    )
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="another file"):
        with open_picture(svg):
            pass


def test_a_huge_svg_is_refused_before_it_is_drawn(two_folders):
    # Arrange
    pytest.importorskip("cairosvg")
    svg = two_folders[0] / "huge.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="900in" height="900in"/>'
    )
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="pixels"):
        with open_picture(svg):
            pass


@pytest.mark.parametrize("side", ["p_legend.png", "p_legend.yaml", "p_hitmap.png"])
def test_a_file_beside_a_figure_replaces_a_link(two_folders, side):
    # Arrange
    project, picture = two_folders
    kept = picture.read_bytes()
    (project / side).symlink_to(picture)
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], label="a", id="line")
    ax.legend(loc="separate")
    # Act
    fr.save(  # stx-allow: STX-FM019
        fig, project / "p.png", validate=False, verbose=False, save_hitmap=True
    )
    # Assert
    assert (picture.read_bytes() == kept, (project / side).is_symlink()) == (
        True,
        False,
    )


# EOF
