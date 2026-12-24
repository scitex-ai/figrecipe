"""A recipe sets how a figure looks, and no other setting of matplotlib."""

import sys

import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._settings import may_set, of_the_machine


def _recipe(tmp_path, **settings):
    from ruamel.yaml import YAML

    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    path = tmp_path / "figure.yaml"
    fr.save(  # stx-allow: STX-FM019
        fig, path.with_suffix(".png"), validate=False, verbose=False
    )
    yaml = YAML()
    data = yaml.load(path.read_text())
    data["figure"].setdefault("rcparams", {}).update(settings)
    with path.open("w") as stream:
        yaml.dump(data, stream)
    return path


def test_a_hook_in_a_recipe_is_refused_by_name(tmp_path):
    # Arrange
    path = _recipe(tmp_path, **{"figure.hooks": ["this:s"]})
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="figure.hooks"):
        fr.reproduce(path)


def test_a_hook_in_a_recipe_is_not_imported(tmp_path):
    # Arrange
    path = _recipe(tmp_path, **{"figure.hooks": ["antigravity:fly_geohash"]})
    sys.modules.pop("antigravity", None)
    # Act
    try:
        fr.reproduce(path)
    except HostRefusal:
        pass
    # Assert
    assert "antigravity" not in sys.modules


def test_a_setting_of_the_authors_machine_is_left_out(tmp_path):
    # Arrange
    import matplotlib as mpl

    path = _recipe(tmp_path, **{"figure.max_open_warning": 0, "savefig.format": "ps"})
    before = mpl.rcParams["figure.max_open_warning"]
    # Act
    fr.reproduce(path)
    # Assert
    assert mpl.rcParams["figure.max_open_warning"] == before


def test_an_appearance_setting_is_applied(tmp_path):
    # Arrange
    path = _recipe(tmp_path, **{"axes.titleweight": "bold"})
    # Act
    fig, _ = fr.reproduce(path)
    # Assert
    assert fig.fig.axes[0].title.get_weight() == "bold"


def test_a_color_cycle_given_as_text_is_left_out(tmp_path):
    # Arrange
    path = _recipe(tmp_path, **{"axes.prop_cycle": "cycler('color', ['#123456'])"})
    # Act
    fig, _ = fr.reproduce(path)
    # Assert
    assert fig.fig.axes[0].lines[0].get_color() != "#123456"


def test_a_recipe_does_not_record_a_hook(tmp_path):
    # Arrange
    import matplotlib as mpl

    from figrecipe.styles._rcparams import capture_rcparams_delta

    # Act
    with mpl.rc_context({"figure.hooks": ["this:s"], "axes.titleweight": "bold"}):
        recorded = capture_rcparams_delta()
    # Assert
    assert ("figure.hooks" in recorded, "axes.titleweight" in recorded) == (False, True)


def test_every_setting_of_this_matplotlib_is_sorted():
    """A setting in neither list is refused; this names the ones there are."""
    # Arrange
    import matplotlib as mpl

    from figrecipe._host._tex_choice import allow_tex

    # Act
    with allow_tex():
        refused = {
            name
            for name in mpl.rcParams
            if not may_set(name) and not of_the_machine(name)
        }
    # Assert
    assert refused == {"figure.hooks"}


# EOF
