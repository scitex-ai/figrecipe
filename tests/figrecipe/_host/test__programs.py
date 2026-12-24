"""A host draws with figrecipe and matplotlib alone, unless it names a program.

The programs here are real executables on ``PATH`` that write down that they ran.
"""

import os
from contextlib import suppress

import matplotlib as mpl
import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._programs import offers
from figrecipe._host._tex import guard_tex
from tests.figrecipe._host.test__tex import (  # noqa: F401 - in_a_host is a fixture
    _environment,
    _recipe,
    in_a_host,
)

NAMES = ("dot", "mmdc", "gs", "pdftops", "ffmpeg", "magick", "inkscape", "latex")


@pytest.fixture
def ran(tmp_path):
    """The folder in which each program leaves a file with its name."""
    seen, programs = tmp_path / "seen", tmp_path / "programs"
    seen.mkdir()
    programs.mkdir()
    for name in NAMES:
        program = programs / name
        program.write_text(f"#!/bin/sh\ntouch '{seen}/{name}'\nexit 1\n")
        program.chmod(0o755)
    with _environment(PATH=f"{programs}{os.pathsep}{os.environ['PATH']}"):
        yield seen


def _mermaid(folder):
    from figrecipe._diagram._mermaid._render import _render_with_mermaid_cli

    _render_with_mermaid_cli("graph LR; a-->b", folder / "m.png", "png", 1.0)


def _mermaid_online(folder):
    from figrecipe._diagram._mermaid._render import _render_with_mermaid_ink

    _render_with_mermaid_ink("graph LR; a-->b", folder / "i.png", "png")


def _graphviz(folder):
    from figrecipe._diagram._graphviz._render import _render_with_graphviz

    _render_with_graphviz("digraph { a -> b }", folder / "g.png", "png")


def _graph(folder):
    from figrecipe.diagram import render_graph

    render_graph([{"id": "a", "title": "a"}], [], layout="dot")


def _postscript(folder):
    from matplotlib import cbook
    from matplotlib.backends import backend_ps

    # What ``ps.usedistiller = ghostscript`` ends in.
    cbook._check_and_log_subprocess(["gs", "-q", str(folder)], backend_ps._log)


def _film(folder):
    from matplotlib.animation import FFMpegWriter
    from matplotlib.figure import Figure

    FFMpegWriter().setup(Figure(), str(folder / "f.mp4"), 72)


def _terminal(folder):
    from figrecipe._django.terminal import start_terminal_server

    start_terminal_server(port=0)


WAYS = [_mermaid, _mermaid_online, _graphviz, _graph, _postscript, _film, _terminal]


@pytest.mark.parametrize("way", WAYS, ids=lambda way: way.__name__)
def test_a_host_says_that_it_does_not_offer_the_program(
    tmp_path,
    in_a_host,  # noqa: F811
    ran,
    way,
):
    # Arrange
    guard_tex()
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="not available"):
        way(tmp_path)


def test_a_host_starts_none_of_them(tmp_path, in_a_host, ran):  # noqa: F811
    # Arrange
    guard_tex()
    # Act
    for way in WAYS:
        with suppress(HostRefusal):
            way(tmp_path)
    # Assert
    assert list(ran.iterdir()) == []


def test_a_graph_is_drawn_without_the_program(in_a_host, ran):  # noqa: F811
    # Arrange
    from figrecipe.diagram import render_graph

    nodes = [{"id": "a", "title": "a"}, {"id": "b", "title": "b"}]
    # Act
    drawn = render_graph(nodes, [{"source": "a", "target": "b"}])
    # Assert
    assert (sorted(drawn.boxes), list(ran.iterdir())) == (["a", "b"], [])


def test_a_host_can_name_a_program(in_a_host):  # noqa: F811
    # Arrange
    names = ("dot", "gs", "mmdc")
    # Act
    with _environment(FIGRECIPE_PROGRAMS="dot, gs"):
        answers = [offers(name) for name in names]
    # Assert
    assert answers == [True, True, False]


def test_a_researcher_uses_what_is_installed(tmp_path, ran):
    # Arrange
    import subprocess

    # Act
    with suppress(subprocess.CalledProcessError):  # the stand-in stops with an error
        _graphviz(tmp_path)
    # Assert
    assert [path.name for path in ran.iterdir()] == ["dot"]


def test_text_is_never_tex_while_a_host_draws(in_a_host):  # noqa: F811
    # Arrange
    from figrecipe._host._turn import drawing

    # Act
    with mpl.rc_context({"text.usetex": True}), drawing():
        inside = mpl.rcParams["text.usetex"]
    # Assert
    assert inside is False


#: Settings of each kind that are not the look of a figure.
OTHERS = {
    "backend": "pgf",
    "savefig.format": "pgf",
    "savefig.directory": "/etc",
    "ps.usedistiller": "ghostscript",
    "animation.ffmpeg_path": "/bin/sh",
    "animation.convert_path": "/bin/sh",
    "datapath": "/etc",
    "webagg.address": "0.0.0.0",
}


@pytest.mark.parametrize("hosted", ["1", "0"])
@pytest.mark.parametrize("name", OTHERS)
def test_a_recipe_sets_only_the_look(name, hosted):
    # Arrange
    from figrecipe.styles._rcparams import apply_recorded_rcparams

    given = {name: OTHERS[name], "lines.linewidth": 3.5}
    # Act
    with _environment(FIGRECIPE_HOSTED=hosted), mpl.rc_context():
        before = mpl.rcParams.get(name)
        apply_recorded_rcparams(given)
        after = (mpl.rcParams.get(name), mpl.rcParams["lines.linewidth"])
    # Assert
    assert after == (before, 3.5)


def test_a_setting_nobody_knows_is_named_in_the_answer(tmp_path, in_a_host):  # noqa: F811
    # Arrange
    def edit(data):
        data["figure"].setdefault("rcparams", {})["figure.hooks"] = ["os:getcwd"]

    path = _recipe(tmp_path, edit)
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="figure.hooks"):
        fr.reproduce(path)


@pytest.fixture
def nothing_installed(tmp_path):
    """No diagram program on ``PATH``; the outside is a closed port of this machine."""
    from urllib.request import install_opener

    empty = tmp_path / "empty"
    empty.mkdir()
    closed = "http://127.0.0.1:9"
    install_opener(None)  # urllib keeps the proxies of the first call of a process
    with _environment(PATH=str(empty), https_proxy=closed, http_proxy=closed, no_proxy=""):
        yield
    install_opener(None)


def _specified(folder):
    from figrecipe.diagram import GraphDiagram

    diagram = GraphDiagram()
    diagram.add_node("a", "A")
    diagram.render(folder / "d.png")


def _pure_mermaid(folder):
    from figrecipe._diagram._mermaid.mermaid import Mermaid

    Mermaid("graph TD; A-->B;").render(folder / "m.png")


@pytest.mark.parametrize("draw", [_specified, _pure_mermaid])
def test_a_diagram_is_never_sent_to_a_website_by_itself(tmp_path, nothing_installed, draw):
    # Arrange
    # Act
    # Assert
    with pytest.raises(RuntimeError, match="No program to draw this diagram"):
        draw(tmp_path)


def test_the_website_is_used_when_it_is_named(tmp_path, nothing_installed):
    # Arrange
    from urllib.error import URLError

    from figrecipe._diagram._mermaid.mermaid import Mermaid

    # Act
    # Assert
    with pytest.raises(URLError):  # it tried, and met the closed port
        Mermaid("graph TD; A-->B;").render(tmp_path / "m.png", backend="mermaid.ink")
