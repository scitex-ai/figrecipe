"""In a host one figure may not ask for an endless amount of work."""

import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from ruamel.yaml import YAML

import figrecipe as fr
from figrecipe._host._hosting import HostRefusal
from figrecipe._host._limits import check_amount, check_call, check_setting
from figrecipe._host._project_files import project_files


@pytest.fixture
def in_a_host():
    before = os.environ.get("FIGRECIPE_HOSTED")
    os.environ["FIGRECIPE_HOSTED"] = "1"
    try:
        yield
    finally:
        os.environ.pop("FIGRECIPE_HOSTED")
        os.environ.update({} if before is None else {"FIGRECIPE_HOSTED": before})


def message(path):
    """What the person reads instead of a figure."""
    try:
        fr.reproduce(path)
    except ValueError as refusal:
        return str(refusal)
    return "drawn"


@pytest.fixture
def project(tmp_path, in_a_host):
    """A figure of a hosted project, and how to change its recipe."""
    with project_files(tmp_path):
        fig, ax = fr.subplots()
        ax.plot([0, 1, 2], [0, 1, 4], id="line")
        fr.save(  # stx-allow: STX-FM019
            fig, tmp_path / "p.png", validate=False, verbose=False
        )

        def changed(change):
            data = YAML(typ="safe").load((tmp_path / "p.yaml").read_text())
            change(data)
            path = tmp_path / "changed.yaml"
            path.write_text(json.dumps(data))
            return path

        yield changed
    plt.close("all")


def _panel(data):
    return next(iter(data["axes"].values()))


def _add_call(function, args, **kwargs):
    def change(data):
        named = [{"name": f"a{i}", "data": value} for i, value in enumerate(args)]
        _panel(data)["calls"].append(
            {"id": "more", "function": function, "args": named, "kwargs": kwargs}
        )

    return change


def _add_setting(name, value):
    def change(data):
        data["figure"].setdefault("rcparams", {})[name] = value

    return change


def _add_panel(name):
    def change(data):
        data["axes"][name] = {"calls": []}
        data["figure"].pop("mm_layout", None)

    return change


def _claim_arrays(number):
    def change(data):
        _panel(data)["calls"][0]["args"][0].update(
            _is_array_list=True, _n_arrays=number
        )

    return change


@pytest.mark.parametrize(
    "change, told",
    [
        (_add_panel("r60c60"), "61 x 61 panels"),
        (_add_panel("r2000c2000"), "2,001 x 2,001 panels"),
        (_add_setting("xtick.minor.ndivs", 100_000_000), "xtick.minor.ndivs"),
        (_add_setting("hist.bins", 2_000_000_000), "hist.bins"),
        (_add_setting("font.size", 20_000), "font.size"),
        (_add_setting("image.lut", 10**9), "image.lut"),
        (_add_setting("path.sketch", [1, 1e-6, 1e-6]), "path.sketch"),
        (_add_setting("lines.dashed_pattern", [1e-6, 1e-6]), "dashes"),
        (_add_call("plot", [[1, 2], [1, 2]], marker="o", markersize=1e6), "markersize"),
        (_add_call("plot", [[1, 2], [1, 2]], linewidth=1e9), "linewidth"),
        (_add_call("scatter", [[1], [1]], s=1e12), "kwargs.s'"),
        (_add_call("contour", [[[1, 2], [3, 4]]], levels=1_000_000), "levels"),
        (_add_call("contour", [[[1, 2], [3, 4]], 1_000_000]), "levels"),
        (_add_call("hist", [[1, 2, 3]], bins=2_000_000_000), "bins"),
        (_add_call("hist", [[1, 2, 3], 2_000_000_000]), "bins"),
        (_add_call("hist", [[0, 1, 2, 3, 1e12]], bins="fd"), "bins"),
        (_add_call("hist2d", [[1, 2], [1, 2]], bins=40_000), "cells"),
        (_add_call("hexbin", [[1, 2], [1, 2]], gridsize=40_000), "gridsize"),
        (_add_call("bar", [[1], [1]], hatch="/" * 100_000), "hatch"),
        (_add_call("text", [0.5, 0.5, "W"], fontsize=20_000), "fontsize"),
        (_add_call("text", [0.5, 0.5, "W" * 1_000_000]), "letters"),
        (_claim_arrays(10_000_000_000), "holds 1"),
    ],
)
def test_a_figure_that_asks_for_too_much_is_refused(project, change, told):
    # Arrange
    path = project(change)
    # Act
    answer = message(path)
    # Assert
    assert told in answer


def test_a_part_used_again_and_again_is_counted_each_time(project, tmp_path):
    # Arrange
    text = project(_add_call("text", [0.5, 0.5, "t"])).read_text()
    data = json.loads(text)
    lines = ["shared:", "- &a0 [1, 1]"]
    lines += [f"- &a{n} [*a{n - 1}, *a{n - 1}]" for n in range(1, 41)]
    path = tmp_path / "again.yaml"
    path.write_text("\n".join(lines) + "\n" + YAML_BODY.format(**_as_yaml(data)))
    # Act
    answer = message(path)
    # Assert
    assert "values" in answer


YAML_BODY = "figure: {figure}\naxes: {axes}\n"


def _as_yaml(data):
    return {key: json.dumps(data[key]) for key in ("figure", "axes")}


def test_a_part_that_contains_itself_is_refused(in_a_host):
    # Arrange
    part = []
    part.append(part)
    # Act
    # Assert
    with pytest.raises(HostRefusal):
        check_amount({"axes": part})


def test_deep_nesting_is_refused(in_a_host):
    # Arrange
    part = {}
    for _ in range(300):
        part = {"axes": part}
    # Act
    # Assert
    with pytest.raises(HostRefusal, match="deep"):
        check_amount(part)


@pytest.mark.parametrize(
    "name, value",
    [
        ("bins", 1000),
        ("bins", list(range(5000))),
        ("levels", 200),
        ("markersize", 40),
        ("linewidth", 30),
        ("s", 5000),
        ("fontsize", 72),
        ("fontsize", "xx-large"),
        ("xtick.minor.ndivs", 10),
        ("dashes", [4, 2, 1, 2]),
        ("linestyle", "--"),
        ("size", [1e9, 2e9]),
    ],
)
def test_real_values_pass(in_a_host, name, value):
    # Arrange
    # Act
    refused = check_setting(name, value)
    # Assert
    assert refused is None


def test_a_large_recording_passes(in_a_host):
    # Arrange
    signal = np.zeros(5_000_000)
    # Act
    refused = check_call("plot", [signal, signal], {"linewidth": 0.5})
    # Assert
    assert refused is None


def test_every_figure_of_the_gallery_passes(in_a_host):
    from figrecipe._django.handlers import gallery

    # Arrange
    folder = Path(gallery.__file__).parents[1] / "gallery_templates"
    paths = sorted(folder.glob("*.yaml"))
    # Act
    with project_files(folder):
        drawn = [fr.reproduce(path)[0] is not None for path in paths]
    plt.close("all")
    # Assert
    assert (len(paths) > 10, all(drawn)) == (True, True)


def test_a_researchers_own_computer_has_no_limits():
    # Arrange
    name, value = "markersize", 1e6
    # Act
    refused = check_setting(name, value)
    # Assert
    assert refused is None


# EOF
