"""A figure of a hosted project whose recipe a test changes."""

import json
import os

import matplotlib.pyplot as plt
import pytest
from ruamel.yaml import YAML

import figrecipe as fr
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


SIGNAL = [float(number % 7) for number in range(1000)]
TEETH = "sawtooth,tooth_size=1e-9"


def _claim_arrays(number):
    def change(data):
        _panel(data)["calls"][0]["args"][0].update(
            _is_array_list=True, _n_arrays=number
        )

    return change


# EOF
