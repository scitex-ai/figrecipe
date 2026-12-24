"""LaTeX text stays a local feature; mathtext works everywhere.

The TeX program in these tests is a real executable on ``PATH`` that writes
down the environment it was started with and stops.
"""

import json
import os
from contextlib import contextmanager, suppress

import pytest

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._project_files import project_files
from figrecipe._host._tex import TEX_LIMITS, check_offered, guard_tex


@contextmanager
def _environment(**values):
    before = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for key, value in before.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


@pytest.fixture
def in_a_host():
    with _environment(FIGRECIPE_HOSTED="1"):
        yield


@pytest.fixture
def tex_program(tmp_path):
    """A ``latex`` on PATH; returns the file its environment is written to."""
    seen = tmp_path / "seen.env"
    program = tmp_path / "bin" / "latex"
    program.parent.mkdir()
    program.write_text(f"#!/bin/sh\nenv > '{seen}'\nexit 1\n")
    program.chmod(0o755)
    path = f"{program.parent}{os.pathsep}{os.environ['PATH']}"
    with _environment(PATH=path):
        yield seen


def _recipe(tmp_path, edit=None):
    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="line")
    ax.set_title("$x^2$")
    path = tmp_path / "figure.yaml"
    with project_files(tmp_path):
        fr.save(  # stx-allow: STX-FM019
            fig, path.with_suffix(".png"), validate=False, verbose=False
        )
    if edit is not None:
        from ruamel.yaml import YAML

        yaml = YAML()
        data = yaml.load(path.read_text())
        edit(data)
        with path.open("w") as stream:
            yaml.dump(data, stream)
    return path


def _in_rcparams(data):
    data["figure"].setdefault("rcparams", {})["text.usetex"] = True


def _in_preamble(data):
    data["figure"].setdefault("rcparams", {})["text.latex.preamble"] = "x"


def _in_pgf(data):
    data["figure"].setdefault("rcparams", {})["pgf.preamble"] = "x"


def _in_style(data):
    data["figure"].setdefault("style", {})["text"] = {"usetex": True}


def _decorations(data):
    return next(iter(data["axes"].values()))["decorations"]


def _in_a_text_option(data):
    _decorations(data)[0]["kwargs"]["usetex"] = True


def _in_a_font_mapping(data):
    _decorations(data)[0]["kwargs"]["fontdict"] = {"usetex": True}


def _in_a_positional_mapping(data):
    _decorations(data)[0]["args"].append({"name": "fontdict", "data": {"usetex": 1}})


def _in_the_figure_title(data):
    data["figure"]["suptitle"] = {"text": "x", "kwargs": {"usetex": "yes"}}


def _in_a_font_file(data):
    _decorations(data)[0]["kwargs"]["font_properties"] = {"fname": "x.ttf"}


EVERY_WAY = [
    _in_rcparams,
    _in_preamble,
    _in_pgf,
    _in_style,
    _in_a_text_option,
    _in_a_font_mapping,
    _in_a_positional_mapping,
    _in_the_figure_title,
    _in_a_font_file,
]


@pytest.mark.parametrize("edit", EVERY_WAY)
def test_a_host_refuses_it_wherever_the_recipe_says_it(tmp_path, in_a_host, edit):
    # Arrange
    path = _recipe(tmp_path, edit)
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        fr.reproduce(path)


@pytest.mark.parametrize(
    "overrides",
    [
        {"manual_overrides": {"text.usetex": True}},
        {"call_overrides": {"line": {"usetex": True}}},
    ],
)
def test_a_host_refuses_it_in_saved_overrides(tmp_path, in_a_host, overrides):
    # Arrange
    path = _recipe(tmp_path)
    path.with_suffix(".overrides.json").write_text(json.dumps(overrides))
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        fr.reproduce(path)


def test_a_host_refuses_it_in_a_declarative_spec(in_a_host):
    # Arrange
    from figrecipe._api._plot import create_figure_from_spec

    spec = {
        "plots": [{"type": "line", "x": [0, 1], "y": [0, 1]}],
        "annotations": [{"x": 0, "y": 0, "text": "a", "usetex": True}],
    }
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        create_figure_from_spec(spec)


def test_a_host_refuses_it_in_a_style_file(tmp_path, in_a_host):
    # Arrange
    style = tmp_path / "mine.yaml"
    style.write_text("text:\n  usetex: true\n")
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        fr.load_style(str(style))


def test_a_host_refuses_it_in_a_bundle(tmp_path, in_a_host):
    # Arrange
    folder = tmp_path / "bundle"
    folder.mkdir()
    (folder / "spec.json").write_text('{"axes": {}}')
    (folder / "style.json").write_text('{"text.usetex": true}')
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        fr.load_bundle(folder)


def test_the_message_says_what_to_do(in_a_host):
    # Arrange
    given = {"figure": {"rcparams": {"text.usetex": True}}}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="Remove that setting"):
        check_offered(given)


def test_a_setting_that_is_off_is_fine(in_a_host):
    # Arrange
    given = {"text.usetex": False, "text.latex.preamble": "", "usetex": None}
    # Act
    answer = check_offered(given)
    # Assert
    assert answer is None


def test_shared_and_circular_nodes_are_refused_without_a_long_search(in_a_host):
    # Arrange
    node = {}
    for _ in range(60):
        node = {"a": node, "b": node}
    node["self"] = node
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        check_offered(node)


def test_mathtext_works_in_a_host(tmp_path, in_a_host):
    # Arrange
    fig, _ = fr.reproduce(_recipe(tmp_path))
    # Act
    fig.fig.canvas.draw()
    # Assert
    assert fig.fig.axes[0].get_title() == "$x^2$"


def _draw_with_tex(preamble=""):
    import matplotlib as mpl
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    guard_tex()
    fig = Figure()
    canvas = FigureCanvasAgg(fig)
    # A new text every time: matplotlib keeps earlier TeX results.
    fig.text(0.5, 0.5, f"figrecipe {os.urandom(8).hex()}", usetex=True)
    with mpl.rc_context({"text.latex.preamble": preamble}):
        canvas.draw()


def test_a_host_never_starts_tex(in_a_host, tex_program):
    # Arrange
    started = tex_program
    # Act
    with suppress(HostRefusal):
        _draw_with_tex()
    # Assert
    assert not started.exists()


def test_a_host_says_why_it_does_not_draw_with_tex(in_a_host, tex_program):
    # Arrange
    draw = _draw_with_tex
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="not available here"):
        draw()


def test_local_tex_runs_with_its_limits_on(tex_program):
    # Arrange
    seen = tex_program
    with suppress(RuntimeError):
        _draw_with_tex()  # the stand-in program stops with an error
    # Act
    env = dict(
        line.split("=", 1) for line in seen.read_text().splitlines() if "=" in line
    )
    # Assert
    assert {key: env.get(key) for key in TEX_LIMITS} == TEX_LIMITS


@pytest.mark.parametrize("edit", [_in_rcparams, _in_a_text_option])
def test_a_local_recipe_uses_tex_when_asked_to(tmp_path, edit):
    # Arrange
    path = _recipe(tmp_path, edit)
    # Act
    fig, _ = fr.reproduce(path, allow_tex=True)
    # Assert
    assert fig.fig.axes[0].title.get_usetex() is True


def test_machine_settings_in_a_recipe_are_not_applied():
    # Arrange
    import matplotlib as mpl

    from figrecipe.styles._rcparams import apply_recorded_rcparams

    # Act
    with mpl.rc_context({"savefig.format": "png"}):
        apply_recorded_rcparams({"savefig.format": "pgf"})
        in_use = mpl.rcParams["savefig.format"]
    # Assert
    assert in_use == "png"


@pytest.mark.parametrize("name", ["sns.load_dataset", "__setattr__"])
def test_only_drawing_calls_are_replayed(tmp_path, name):
    # Arrange
    pytest.importorskip("seaborn")

    def edit(data):
        _decorations(data)[0].update(function=name, args=[], kwargs={})

    path = _recipe(tmp_path, edit)
    # Act
    # Assert
    with pytest.warns(UserWarning):
        fr.reproduce(path)


# EOF
