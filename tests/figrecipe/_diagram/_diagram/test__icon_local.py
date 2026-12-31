"""Pack icons are copied next to the figure and drawn/recorded from the copy."""

import os
import sys
import uuid
from zipfile import ZipFile

import pytest

_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    '<path d="M0 0H16V16H0Z"/></svg>'
)
_OPENS = []
_ACTIVE = []


def _hook(event, args):
    if event == "open" and _ACTIVE:
        _OPENS.append(os.path.realpath(str(args[0])))


sys.addaudithook(_hook)


@pytest.fixture
def setup(tmp_path):
    """A pack in a 'cache' folder and a project folder for the figure."""
    from figrecipe.diagram import Diagram, register_icon_pack

    cache = tmp_path / "cache"
    (cache / "solid").mkdir(parents=True)
    (cache / "solid" / "server.svg").write_text(_SVG)
    pack = f"local-{uuid.uuid4().hex[:8]}@2"
    register_icon_pack(pack, cache)
    project = tmp_path / "project"
    d = Diagram(width_mm=60, height_mm=30)
    d.add_icon("srv", f"{pack}:solid/server", 30, 15, width_mm=8, height_mm=8)
    return d, pack, cache, project


def test_save_copies_the_icon_next_to_the_figure(setup):
    # Arrange
    d, pack, _cache, project = setup
    # Act
    d.save(project / "fig.png", save_debug=False)
    # Assert
    assert (project / "fig_icons" / pack / "solid" / "server.svg").is_file()


def test_recipe_points_at_the_project_copy(setup):
    # Arrange
    d, pack, _cache, project = setup
    d.save(project / "fig.png", save_debug=False)
    # Act
    (asset,) = d.to_dict()["icon_assets"]
    # Assert
    assert asset["file"] == f"fig_icons/{pack}/solid/server.svg"


def test_icon_input_is_the_project_copy_not_the_cache(setup):
    # Arrange
    from figrecipe._serializer._clew import collecting_inputs

    d, pack, cache, project = setup
    # Act
    with collecting_inputs() as inputs:
        d.save(project / "fig.png", save_debug=False)
    # Assert
    assert inputs == [
        os.path.realpath(project / "fig_icons" / pack / "solid" / "server.svg")
    ]


def test_second_save_does_not_touch_the_cache(setup):
    # Arrange
    d, _pack, cache, project = setup
    d.save(project / "fig.png", save_debug=False)
    cached = os.path.realpath(cache / "solid" / "server.svg")
    _OPENS.clear()
    _ACTIVE.append(True)
    # Act
    try:
        d.save(project / "fig.png", save_debug=False)
    finally:
        _ACTIVE.clear()
    # Assert
    assert cached not in _OPENS


def test_copy_icons_false_draws_from_the_cache(setup):
    # Arrange
    d, _pack, _cache, project = setup
    # Act
    d.save(project / "fig.png", save_debug=False, copy_icons=False)
    # Assert
    assert not (project / "fig_icons").exists()


def _replay_in_fresh_process(recipe, output, cwd):
    import subprocess

    return subprocess.run(
        [
            sys.executable,
            "-m",
            "figrecipe",
            "reproduce",
            str(recipe),
            "-o",
            str(output),
        ],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.fixture
def saved_diagram_with_icon(setup):
    diagram, _pack, cache, project = setup
    diagram.add_box(
        "host", "Workstation", x_mm=30, y_mm=24, width_mm=36, height_mm=10, padding_mm=2
    )
    diagram.save(project / "fig.png", save_debug=False)
    return project, cache


def _replay_icon_roundtrip(source, cache):
    output = cache / "export" / "replayed.svg"
    roundtrip = cache / "roundtrip" / "replayed.svg"
    result = _replay_in_fresh_process(source, output, cache)
    final = _replay_in_fresh_process(output.with_suffix(".yaml"), roundtrip, cache)
    return result, final, roundtrip


def test_yaml_replay_uses_the_copied_icon_without_pack_registration(
    saved_diagram_with_icon,
):
    # Arrange
    project, cache = saved_diagram_with_icon
    # Act
    result, final, roundtrip = _replay_icon_roundtrip(project / "fig.yaml", cache)
    # Assert
    assert (result.returncode, final.returncode, roundtrip.is_file()) == (
        0,
        0,
        True,
    ), result.stderr + final.stderr


def test_zip_replay_uses_the_copied_icon_without_pack_registration(
    saved_diagram_with_icon,
):
    # Arrange
    project, cache = saved_diagram_with_icon
    source = project / "portable.zip"
    with ZipFile(source, "w") as archive:
        archive.write(project / "fig.yaml", "recipe.yaml")
        for icon in (project / "fig_icons").rglob("*.svg"):
            archive.write(icon, icon.relative_to(project))
    # Act
    result, final, roundtrip = _replay_icon_roundtrip(source, cache)
    # Assert
    assert (result.returncode, final.returncode, roundtrip.is_file()) == (
        0,
        0,
        True,
    ), result.stderr + final.stderr


def test_replay_still_verifies_the_copied_icon(setup):
    # Arrange
    diagram, pack, cache, project = setup
    diagram.save(project / "fig.png", save_debug=False)
    icon = project / "fig_icons" / pack / "solid" / "server.svg"
    icon.write_text(_SVG.replace("16V16", "15V15"))
    output = cache / "replayed.svg"
    # Act
    result = _replay_in_fresh_process(project / "fig.yaml", output, cache)
    # Assert
    assert (
        result.returncode,
        "does not match its recipe SHA-256" in result.stderr,
        output.exists(),
    ) == (1, True, False)
