"""Files a figure names stay in its project, and writing never follows a link."""

import os
import stat
import threading
import time
from contextlib import nullcontext, suppress

import pytest

from figrecipe._host._hosting import HostRefusal
from figrecipe._host._project_files import (
    copy_result,
    link_beside,
    locate,
    make_folder,
    move_file,
    open_named,
    project_files,
    recipe_files,
    refuse_links,
    remove_file,
    replace_file,
    scratch_folder,
    write_beside,
)


@pytest.fixture
def project(tmp_path):
    """``mine`` is the project; ``other`` is a neighbour."""
    for name in ("mine", "other"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "data.csv").write_text(name)
    return tmp_path / "mine"


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        if before is None:
            os.environ.pop("FIGRECIPE_HOSTED")
        else:
            os.environ["FIGRECIPE_HOSTED"] = before


def _read(path):
    with open_named(path, "r") as stream:
        return stream.read()


def test_a_local_name_means_what_it_says(project):
    # Arrange
    path = project.parent / "other" / "data.csv"
    # Act
    text = _read(path)
    # Assert
    assert text == "other"


def test_a_project_file_opens_by_its_relative_name(project):
    # Arrange
    name = "data.csv"
    # Act
    with project_files(project):
        text = _read(name)
    # Assert
    assert text == "mine"


@pytest.mark.parametrize("name", ["../other/data.csv", "/etc/hostname", "a\0b"])
def test_a_name_outside_the_project_is_refused(project, name):
    # Arrange
    outside = name
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        locate(outside)


def test_a_link_that_leads_out_is_refused(project):
    # Arrange
    (project / "x.csv").symlink_to(project.parent / "other" / "data.csv")
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        _read("x.csv")


def test_a_link_inside_the_project_is_read(project):
    # Arrange
    (project / "x.csv").symlink_to("data.csv")
    # Act
    with project_files(project):
        text = _read("x.csv")
    # Assert
    assert text == "mine"


def test_only_a_regular_file_is_read(project):
    # Arrange
    os.mkfifo(project / "pipe")
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        _read("pipe")


def test_a_missing_file_is_simply_missing(project):
    # Arrange
    name = "absent.csv"
    # Act
    # Assert
    with project_files(project), pytest.raises(FileNotFoundError):
        _read(name)


def test_a_host_without_a_declared_project_reads_nothing(project, in_a_host):
    # Arrange
    path = project / "data.csv"
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        _read(path)


def test_there_a_recipe_still_reaches_its_own_folder(project, in_a_host):
    # Arrange
    recipe = project / "figure.yaml"
    # Act
    with recipe_files(recipe):
        text = _read(project / "data.csv")
    # Assert
    assert text == "mine"


@pytest.mark.parametrize(
    "scope", [nullcontext, project_files], ids=["local", "in a project"]
)
def test_a_replaced_link_leaves_its_target_alone(project, scope):
    # Arrange
    target = project.parent / "other" / "data.csv"
    (project / "x.csv").symlink_to(target)
    # Act
    with scope(project):
        write_beside(project / "x.csv", b"new")
    texts = (target.read_text(), (project / "x.csv").read_text())
    # Assert
    assert texts == ("other", "new")


def test_nothing_is_written_through_a_linked_folder(project):
    # Arrange
    (project / "sub").symlink_to(project.parent / "other", target_is_directory=True)
    # Act
    with project_files(project), suppress(HostRefusal):
        replace_file(project / "sub" / "data.csv", b"new")
    # Assert
    assert (project.parent / "other" / "data.csv").read_text() == "other"


def test_no_folder_is_made_through_a_linked_folder(project):
    # Arrange
    (project / "sub").symlink_to(project.parent / "other", target_is_directory=True)
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        make_folder(project / "sub" / "deeper")


def test_no_link_is_made_through_a_linked_folder(project):
    # Arrange
    (project / "sub").symlink_to(project.parent / "other", target_is_directory=True)
    # Act
    # Assert
    with project_files(project), pytest.raises(HostRefusal):
        link_beside(project / "sub" / "data.csv", "elsewhere")


def test_a_replaced_file_keeps_its_permissions(project):
    # Arrange
    path = project / "data.csv"
    path.chmod(0o640)
    # Act
    replace_file(path, b"new")
    # Assert
    assert stat.S_IMODE(path.stat().st_mode) == 0o640


def test_replacing_leaves_no_partial_file(project):
    # Arrange
    path = project / "data.csv"
    # Act
    replace_file(path, b"new")
    # Assert
    assert [p.name for p in project.iterdir()] == ["data.csv"]


def test_a_link_beside_a_figure_is_named_in_the_refusal(project):
    # Arrange
    (project / "x.png").symlink_to("nowhere")
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="x.png"):
        refuse_links(project / "data.csv", project / "x.png")


@pytest.mark.parametrize(
    "change",
    [
        {"figure": {"style": "/elsewhere/style.yaml"}},
        {"plots": [{"type": "line", "x": "a", "y": "b", "data_file": "/x/t.csv"}]},
        {"plots": [{"type": "line", "x": "/x/t.csv", "y": [1]}]},
    ],
)
def test_a_spec_in_a_host_names_no_files(in_a_host, change):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = {"plots": [{"type": "line", "x": [0], "y": [0]}], **change}
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        create_figure_from_spec(spec)


@pytest.mark.parametrize(
    "write",
    [
        lambda path: replace_file(path, b"new"),
        lambda path: write_beside(path, b"new"),
        lambda path: make_folder(path),
        lambda path: link_beside(path, "elsewhere"),
        lambda path: copy_result(__file__, path),
        lambda path: remove_file(path),
        lambda path: move_file(path, path.with_name("moved")),
    ],
)
def test_a_host_without_a_declared_project_writes_nothing(project, in_a_host, write):
    # Arrange
    path = project / "data.csv"
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        write(path)


def test_a_thread_does_not_write_outside_the_project(project, in_a_host):
    # Arrange
    outside = project.parent / "other" / "data.csv"

    def write():
        with suppress(HostRefusal):
            replace_file(outside, b"new")

    # Act
    with project_files(project):
        thread = threading.Thread(target=write)
        thread.start()
        thread.join()
    # Assert
    assert outside.read_text() == "other"


@pytest.mark.parametrize("change", [remove_file, lambda path: move_file(path, "got")])
def test_a_linked_folder_loses_nothing(project, change):
    # Arrange
    (project / "sub").symlink_to(project.parent / "other", target_is_directory=True)
    # Act
    with project_files(project), suppress(HostRefusal):
        change(project / "sub" / "data.csv")
    # Assert
    assert (project.parent / "other" / "data.csv").read_text() == "other"


def test_a_moved_file_keeps_an_existing_name(project):
    # Arrange
    (project / "a.csv").write_text("a")
    # Act
    # Assert
    with project_files(project), pytest.raises(FileExistsError):
        move_file("a.csv", "data.csv")


def test_figrecipes_own_temporary_folder_is_open_in_a_project(project):
    # Arrange
    with project_files(project), scratch_folder() as folder:
        replace_file(folder / "x.txt", b"scratch")
        # Act
        text = _read(folder / "x.txt")
    # Assert
    assert text == "scratch"


def test_a_figure_is_saved_and_checked_in_a_project(project, in_a_host):
    # Arrange
    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.plot(list(range(300)), list(range(300)), id="line")
    # Act
    with project_files(project):
        *_, checked = fr.save(  # stx-allow: STX-FM019
            fig, project / "plot.png", verbose=False
        )
    # Assert
    assert checked.valid is True


def _close_left_open(root):
    """Close what a stop left open under ``root``. Only for the one thread that
    opens files there, between two of its reads: it then holds none of them."""
    for fd in os.listdir("/proc/self/fd") if os.path.isdir("/proc/self/fd") else []:
        with suppress(OSError):
            if os.readlink(f"/proc/self/fd/{fd}").startswith(str(root)):
                os.close(int(fd))


def test_many_stops_never_close_a_file_twice(project, in_a_host):
    """A second close would hit the file somebody else opened in between.

    A stop may leave a file open (never close one twice). Thousands of stops are
    sent, so the reading thread closes what was left between its reads.
    """
    # Arrange
    from figrecipe._host._turn import _send, _Stop

    deep = project.joinpath(*"abcdefghijklmnop")
    deep.mkdir(parents=True)
    (deep / "data.csv").write_text("mine")
    errors, end = [], time.monotonic() + 4

    def reads():
        while time.monotonic() < end:
            with suppress(_Stop):
                _close_left_open(project)
            with suppress(_Stop):
                try:
                    with project_files(project):
                        _read(deep / "data.csv")
                except OSError as exc:
                    errors.append(repr(exc))

    def reads_to_the_end():
        while time.monotonic() < end:
            with suppress(_Stop):
                reads()

    reader = threading.Thread(target=reads_to_the_end)
    # Act
    reader.start()
    while time.monotonic() < end - 0.5:
        _send(reader.ident)
        time.sleep(0.0003)
    reader.join()
    # Assert
    assert errors == []


# EOF
