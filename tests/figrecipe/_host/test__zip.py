"""Bundles follow the project rule like every other file."""

import os
import zipfile

import pytest

import figrecipe as fr
from figrecipe._host import _zip
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._project_files import project_files


@pytest.fixture
def project(tmp_path):
    """``mine`` in a host, beside ``other``, which holds a bundle."""
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    for name in ("mine", "other"):
        (tmp_path / name).mkdir()
    other = tmp_path / "other"
    (other / "spec.json").write_text('{"axes": {}}')
    (other / "data.csv").write_text("x\n1\n")
    with zipfile.ZipFile(other / "bundle.zip", "w") as bundle:
        bundle.writestr("spec.json", '{"axes": {}}')
    try:
        yield tmp_path / "mine"
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})


def _figure():
    fig, ax = fr.subplots()
    ax.plot(list(range(300)), list(range(300)), id="line")
    return fig


@pytest.mark.parametrize("name", ["", "bundle.zip"])
def test_a_bundle_of_another_project_is_refused(project, name):
    # Arrange
    path = project.parent / "other" / name
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        fr.load_bundle(path)


@pytest.mark.parametrize("linked", ["spec.json", "data.csv"])
def test_a_folder_bundle_with_members_that_lead_out_is_refused(project, linked):
    # Arrange
    folder = project / "bundle"
    folder.mkdir()
    (folder / "spec.json").write_text('{"axes": {}}')
    (folder / linked).unlink(missing_ok=True)
    (folder / linked).symlink_to(project.parent / "other" / linked)
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        fr.load_bundle(folder)


def test_a_recipe_in_a_zip_of_the_project_opens(project):
    # Arrange
    with project_files(project):
        fr.save(  # stx-allow: STX-FM019
            _figure(), project / "plot.png", validate=False, verbose=False
        )
    with zipfile.ZipFile(project / "r.zip", "w") as bundle:
        bundle.write(project / "plot.yaml", "recipe.yaml")
        for path in (project / "plot_data").iterdir():
            bundle.write(path, f"plot_data/{path.name}")
    # Act
    with project_files(project):
        fig, _ = fr.reproduce(project / "r.zip")
    # Assert
    assert len(fig.fig.axes[0].lines[0].get_xdata()) == 300


def test_a_bundle_is_saved_and_opened_in_the_project(project):
    # Arrange
    path = project / "plot.zip"
    # Act
    with project_files(project):
        fr.save_bundle(_figure(), path, verbose=False)
        fig, _ = fr.reproduce_bundle(path)
    # Assert
    assert len(fig.fig.axes[0].lines) == 1


def test_a_panel_bundle_is_saved_in_the_project(project):
    # Arrange
    path = project / "plot.fig.zip"
    # Act
    with project_files(project):
        fr.save(_figure(), path, verbose=False)  # stx-allow: STX-FM019
        panels = fr.Figz(path).list_panel_ids()
    # Assert
    assert panels == ["A"]


def test_a_bundle_that_grows_too_large_is_refused(project):
    # Arrange
    with zipfile.ZipFile(project / "big.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("spec.json", b" " * (_zip.MAX_UNPACKED_BYTES + 1))
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal, match="too large"):
        fr.load_bundle(project / "big.zip")


# EOF
