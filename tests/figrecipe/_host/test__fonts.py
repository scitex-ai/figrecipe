"""A host takes fonts by family name, however the file is written."""

import os
from pathlib import Path

import matplotlib as mpl
import pytest
from matplotlib.font_manager import FontProperties

from figrecipe._host._fonts import guard_fonts, names_a_file
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._tex import check_offered

FONT = str(Path(mpl.get_data_path()) / "fonts/ttf/STIXNonUniBol.ttf")


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    guard_fonts()
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})


@pytest.fixture
def own_font(tmp_path):
    path = tmp_path / "own_font.ttf"
    path.write_bytes(Path(FONT).read_bytes())
    return str(path)


@pytest.mark.parametrize(
    "name",
    ["font", "fontproperties", "font_properties", "prop", "title_fontproperties"],
)
@pytest.mark.parametrize(
    "pattern", [":file=/x.ttf", "Sans:size=9:file=/x.ttf", ": file=/x"]
)
def test_a_pattern_that_names_a_file_is_found(name, pattern):
    # Arrange
    setting = name
    # Act
    found = names_a_file(setting, pattern)
    # Assert
    assert found is True


@pytest.mark.parametrize(
    "name, value",
    [
        ("fontproperties", "DejaVu Sans:bold:size=9"),
        ("fontproperties", "A\\:file"),
        ("label", "see :file=notes"),
        ("fontsize", 9),
    ],
)
def test_other_settings_are_left_alone(name, value):
    # Arrange
    setting = name
    # Act
    found = names_a_file(setting, value)
    # Assert
    assert found is False


def test_mathtext_settings_are_read_too(in_a_host):
    # Arrange
    recipe = {"figure": {"rcparams": {"mathtext.rm": ":file=/x.ttf"}}}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="font family"):
        check_offered(recipe)


@pytest.mark.parametrize("how", ["pattern", "fname", "path"])
def test_a_host_opens_no_font_by_its_file(in_a_host, own_font, how):
    # Arrange
    given = {
        "pattern": ":file=" + own_font.replace("_", "\\_"),
        "fname": {"fname": own_font},
        "path": Path(own_font),
    }
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        FontProperties._from_any(given[how])


def test_an_installed_font_file_is_fine(in_a_host):
    # Arrange
    from matplotlib.font_manager import findfont

    installed = findfont("DejaVu Sans")
    # Act
    font = FontProperties(fname=installed)
    # Assert
    assert font.get_file() == installed


def test_a_local_font_file_is_fine(own_font):
    # Arrange
    guard_fonts()
    # Act
    font = FontProperties(fname=own_font)
    # Assert
    assert font.get_file() == own_font


def test_a_font_that_is_not_a_file_is_refused(tmp_path):
    # Arrange
    guard_fonts()
    os.mkfifo(tmp_path / "pipe.ttf")
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        FontProperties(fname=str(tmp_path / "pipe.ttf"))


def test_an_installed_font_is_known_through_a_linked_folder(tmp_path, in_a_host):
    # Arrange
    import os

    from matplotlib.font_manager import findfont

    installed = findfont("DejaVu Sans")
    linked = tmp_path / "fonts"
    linked.symlink_to(os.path.dirname(installed), target_is_directory=True)
    same = str(linked / os.path.basename(installed))
    # Act
    font = FontProperties(fname=same)
    # Assert
    assert font.get_file() == same
