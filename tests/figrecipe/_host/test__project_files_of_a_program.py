"""A program of a host saves its figures where it wants to, and only there."""

import os
from pathlib import Path

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal

VALUES = {
    "numbers": ([0, 1, 2, 3], [1, 3, 2, 5]),
    "floats": (np.linspace(0, 1, 13), np.linspace(2, 1, 13) ** 2),
    "with a gap": ([0, 1, 2, 3], [1.0, float("nan"), 2.0, 5.0]),
    "words": (["a", "b", "c"], [3, 1, 2]),
    "days": (np.array(["2026-01-01", "2026-02-01"], dtype="datetime64[D]"), [1, 2]),
}


def _figure(x, y):
    fig, ax = fr.subplots()
    ax.plot(x, y, id="line")
    return fig


@pytest.fixture(params=["alone", "in a host"])
def place(request):
    """The two places a program runs in."""
    if request.param == "in a host":
        request.getfixturevalue("in_a_host")
    return request.param


@pytest.mark.parametrize("data_format", ["csv", "npz", "inline"])
@pytest.mark.parametrize("name", VALUES)
def test_a_saved_figure_is_drawn_again_the_same(tmp_path, place, data_format, name):
    """``fr.save`` draws the recipe again and compares the two pictures."""
    # Arrange
    fig = _figure(*VALUES[name])
    # Act
    *_, checked = fr.save(  # stx-allow: STX-FM019
        fig, tmp_path / "new" / "plot.png", data_format=data_format, verbose=False
    )
    # Assert
    assert checked.valid is True


def test_inline_data_stands_in_the_recipe_and_comes_back(tmp_path):
    # Arrange
    fig = _figure([0, 1, 2], [5, 7, 6])
    fr.save(  # stx-allow: STX-FM019
        fig, tmp_path / "plot.png", data_format="inline", verbose=False
    )
    # Act
    again, _ = fr.reproduce(tmp_path / "plot.yaml")
    # Assert
    assert list(again.fig.axes[0].lines[0].get_ydata()) == [5, 7, 6]


@pytest.mark.parametrize("save", ["save", "savefig", "save_recipe"])
def test_every_way_to_save_tells_the_name_it_was_given(tmp_path, in_a_host, save):
    # Arrange
    (tmp_path / "real").mkdir()
    (tmp_path / "linked").symlink_to("real")
    fig, path = _figure([0, 1], [1, 2]), tmp_path / "linked" / "plot.yaml"
    ways = {
        "save": lambda: fr.save(fig, path, verbose=False)[1],  # stx-allow: STX-FM019
        "savefig": lambda: fig.savefig(path, verbose=False)[1],
        "save_recipe": lambda: fig.save_recipe(path),
    }
    # Act
    told = ways[save]()
    # Assert
    assert (told, (tmp_path / "real" / "plot.yaml").is_file()) == (path, True)


def test_a_name_relative_to_the_working_folder_is_kept(tmp_path, in_a_host):
    # Arrange
    before = os.getcwd()
    os.chdir(tmp_path)
    # Act
    try:
        image, *_ = fr.save(  # stx-allow: STX-FM019
            _figure([0, 1], [1, 2]), "figures/plot.png", verbose=False
        )
    finally:
        os.chdir(before)
    # Assert
    assert (image, (tmp_path / "figures/plot.png").is_file()) == (
        Path("figures/plot.png"),
        True,
    )


@pytest.fixture
def relative_recipe(tmp_path, in_a_host):
    from matplotlib import pyplot as plt

    before = os.getcwd()
    figure = _figure([0, 1, 2], [5, 7, 6])
    image = Path("figures/plot.png")
    os.chdir(tmp_path)
    try:
        figure.savefig(image, verbose=False)
        yield image
    finally:
        os.chdir(before)
        plt.close(figure.fig)


@pytest.mark.parametrize("extension", [".yaml", ".png"])
def test_replay_from_the_working_folder_in_a_host(relative_recipe, extension):
    # Arrange
    from matplotlib import pyplot as plt

    path = relative_recipe.with_suffix(extension)

    # Act
    figure, axes = fr.reproduce(path)
    plt.close(figure.fig)

    # Assert
    assert list(axes.lines[0].get_ydata()) == [5, 7, 6]


def test_validate_from_the_working_folder_in_a_host(relative_recipe):
    # Arrange
    path = relative_recipe.with_suffix(".yaml")

    # Act
    result = fr.validate(path)

    # Assert
    assert (result.valid, result.mse) == (True, 0)


def test_replay_uses_the_declared_project_base(relative_recipe):
    # Arrange
    from matplotlib import pyplot as plt

    from figrecipe._host._project_files import project_files

    # Act
    with project_files(Path.cwd(), base=relative_recipe.parent):
        figure, axes = fr.reproduce(relative_recipe.name)
    plt.close(figure.fig)

    # Assert
    assert list(axes.lines[0].get_ydata()) == [5, 7, 6]


@pytest.fixture
def relative_archive(relative_recipe):
    from zipfile import ZipFile

    source = relative_recipe.with_suffix(".yaml")
    archive = relative_recipe.with_suffix(".zip")
    with ZipFile(archive, "w") as bundle:
        bundle.write(source, "recipe.yaml")
        for data in source.parent.joinpath("plot_data").glob("*"):
            bundle.write(data, data.relative_to(source.parent))
    return archive


def test_replay_relative_zip_in_a_host(relative_archive):
    # Arrange
    from matplotlib import pyplot as plt

    # Act
    figure, axes = fr.reproduce(relative_archive)
    plt.close(figure.fig)

    # Assert
    assert list(axes.lines[0].get_ydata()) == [5, 7, 6]


@pytest.mark.parametrize("extension", [".yaml", ".png", ".zip"])
def test_inspect_relative_recipe_metadata_in_a_host(relative_archive, extension):
    # Arrange
    source = relative_archive.with_suffix(extension)

    # Act
    metadata = fr.info(source)

    # Assert
    assert (metadata["n_axes"], metadata["calls"][0]["function"]) == (1, "plot")


@pytest.mark.parametrize("extension", [".yaml", ".png", ".zip"])
def test_extract_relative_recipe_data_in_a_host(relative_archive, extension):
    # Arrange
    source = relative_archive.with_suffix(extension)

    # Act
    data = fr.extract_data(source)

    # Assert
    assert list(data["line"]["y"]) == [5, 7, 6]


def test_inspect_bundle_directory_relative_to_the_project_base(relative_recipe):
    # Arrange
    from figrecipe._host._project_files import project_files

    directory = relative_recipe.parent / "bundle"
    directory.mkdir()
    recipe = relative_recipe.with_suffix(".yaml")
    (directory / "recipe.yaml").write_bytes(recipe.read_bytes())

    # Act
    with project_files(Path.cwd(), base=directory.parent):
        metadata = fr.info(directory.name)

    # Assert
    assert metadata["n_axes"] == 1


def test_extract_data_beside_a_linked_recipe_in_the_project(relative_recipe):
    # Arrange
    from figrecipe._host._project_files import project_files

    source = relative_recipe.with_suffix(".yaml")
    alias = Path("links/latest.yaml")
    alias.parent.mkdir()
    alias.symlink_to(Path("..") / source)

    # Act
    with project_files(Path.cwd(), base=alias.parent):
        data = fr.extract_data(alias.name)

    # Assert
    assert list(data["line"]["y"]) == [5, 7, 6]


@pytest.fixture
def relative_layered_bundle(relative_recipe):
    from matplotlib import pyplot as plt

    path = relative_recipe.with_suffix(".plt.zip")
    figure = _figure([0, 1, 2], [5, 7, 6])
    try:
        figure.savefig(path, verbose=False)
    finally:
        plt.close(figure.fig)
    return path


def test_load_relative_layered_bundle_in_a_host(relative_layered_bundle):
    # Arrange
    path = relative_layered_bundle

    # Act
    spec, _, data = fr.load_bundle(path)

    # Assert
    assert (len(spec["axes"]), list(data["line_y"])) == (1, [5, 7, 6])


def test_draw_relative_layered_bundle_in_a_host(relative_layered_bundle):
    # Arrange
    from matplotlib import pyplot as plt

    # Act
    figure, _ = fr.reproduce_bundle(relative_layered_bundle)
    plt.close(figure.fig)

    # Assert
    assert list(figure.fig.axes[0].lines[0].get_ydata()) == [5, 7, 6]


def test_nothing_is_written_through_a_link_beside_it(tmp_path, in_a_host):
    # Arrange
    outside = tmp_path / "outside"
    outside.mkdir()
    folder = tmp_path / "figures"
    folder.mkdir()
    (folder / "plot_data").symlink_to(outside)
    fig, answer = _figure(np.arange(500), np.arange(500)), "saved"
    # Act
    try:
        fr.save(fig, folder / "plot.png", verbose=False)  # stx-allow: STX-FM019
    except HostRefusal:
        answer = "refused"
    # Assert
    assert (answer, list(outside.iterdir())) == ("refused", [])
