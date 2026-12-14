#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recipes are byte-identical across re-runs under SOURCE_DATE_EPOCH.

Research repositories commit recipes next to figures; a redraw of an
unchanged figure must not rewrite its recipe, or "regenerate and compare with
git" always reports drift.
"""

import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
import yaml

import figrecipe as fr

VAR = "SOURCE_DATE_EPOCH"
EPOCH = "1700000000"
EPOCH_ISO = "2023-11-14T22:13:20+00:00"
SRC = str(Path(__file__).resolve().parents[3] / "src")

_SCRIPT = """
import sys
import matplotlib
matplotlib.use("Agg")
import numpy as np
import figrecipe as fr
fig, ax = fr.subplots()
ax.plot(np.arange(50), np.sin(np.arange(50) / 5.0), id="wave")
ax.set_xlabel("t")
fr.save(fig, sys.argv[1], validate=False, verbose=False)
"""


def _with_env(value):
    saved = os.environ.get(VAR)
    if value is None:
        os.environ.pop(VAR, None)
    else:
        os.environ[VAR] = value
    yield
    if saved is None:
        os.environ.pop(VAR, None)
    else:
        os.environ[VAR] = saved


def _draw(out: Path, scale: float = 5.0, fig_id=None, validate=False):
    fig, ax = fr.subplots()
    ax.plot(np.arange(50), np.sin(np.arange(50) / scale), id="wave")
    ax.set_xlabel("t")
    if fig_id is not None:
        fig.record.id = fig_id
    fr.save(fig, out, validate=validate, verbose=False)
    plt.close("all")
    return fig, out.with_suffix(".yaml")


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text())


def _run_script(out: Path) -> Path:
    env = dict(os.environ, SOURCE_DATE_EPOCH=EPOCH, MPLBACKEND="Agg")
    env["PYTHONPATH"] = SRC + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run(
        [sys.executable, "-c", _SCRIPT, str(out)], env=env, check=True, timeout=300
    )
    return out.with_suffix(".yaml")


@pytest.fixture(scope="module")
def pinned(tmp_path_factory):
    """Figures drawn under SOURCE_DATE_EPOCH, keyed by role."""
    yield from _pinned(tmp_path_factory.mktemp("pinned"))


def _pinned(root: Path):
    env = _with_env(EPOCH)
    next(env)
    out = {}
    # The default save path (with its replay check) for the pair compared.
    out["fig_a"], out["a"] = _draw(root / "a" / "fig.png", validate=True)
    _, out["b"] = _draw(root / "b" / "fig.png", validate=True)
    _, out["other_data"] = _draw(root / "c" / "fig.png", scale=7.0)
    _, out["given"] = _draw(root / "d" / "fig.png", fig_id="fig_mine")
    _, out["left"] = _draw(root / "left.png", scale=5.0)
    _, out["right"] = _draw(root / "right.png", scale=7.0)
    for name in ("c1", "c2"):
        sources = {(0, 0): out["left"], (0, 1): out["right"]}
        fig, _axes = fr.compose(layout=(1, 2), sources=sources)
        fr.save(fig, root / name / "composed.png", validate=False, verbose=False)
        plt.close("all")
        out[name] = root / name / "composed.yaml"
    yield out
    next(env, None)


@pytest.fixture(scope="module")
def unpinned(tmp_path_factory):
    root = tmp_path_factory.mktemp("unpinned")
    env = _with_env(None)
    next(env)
    out = {}
    _, out["a"] = _draw(root / "a" / "fig.png")
    _, out["b"] = _draw(root / "b" / "fig.png")
    yield out
    next(env, None)


def test_same_figure_twice_is_byte_identical(pinned):
    # Arrange
    paths = (pinned["a"], pinned["b"])
    # Act
    contents = {p.read_bytes() for p in paths}
    # Assert
    assert len(contents) == 1


def test_created_is_the_source_date_epoch(pinned):
    # Arrange
    recipe = _load(pinned["a"])
    # Act
    created = recipe["created"]
    # Assert
    assert created == EPOCH_ISO


def test_every_call_timestamp_is_the_source_date_epoch(pinned):
    # Arrange
    recipe = _load(pinned["a"])
    # Act
    stamps = {
        c["timestamp"]
        for ax in recipe["axes"].values()
        for c in ax.get("calls", []) + ax.get("decorations", [])
    }
    # Assert
    assert stamps == {EPOCH_ISO}


def test_separate_processes_write_identical_recipes(tmp_path):
    # Arrange
    outs = (tmp_path / "p1" / "fig.png", tmp_path / "p2" / "fig.png")
    # Act
    contents = {_run_script(o).read_bytes() for o in outs}
    # Assert
    assert len(contents) == 1


def test_figures_with_different_data_get_different_ids(pinned):
    # Arrange
    paths = (pinned["a"], pinned["other_data"])
    # Act
    ids = {_load(p)["id"] for p in paths}
    # Assert
    assert len(ids) == 2


def test_in_memory_record_id_matches_the_saved_id(pinned):
    # Arrange
    fig = pinned["fig_a"]
    # Act
    saved_id = _load(pinned["a"])["id"]
    # Assert
    assert fig.record.id == saved_id


def test_a_given_id_is_never_replaced(pinned):
    # Arrange
    recipe = _load(pinned["given"])
    # Act
    saved_id = recipe["id"]
    # Assert
    assert saved_id == "fig_mine"


def test_compose_of_saved_panels_is_byte_identical(pinned):
    # Arrange
    paths = (pinned["c1"], pinned["c2"])
    # Act
    contents = {p.read_bytes() for p in paths}
    # Assert
    assert len(contents) == 1


def test_composed_figure_reproduces(pinned):
    # Arrange
    path = pinned["c1"]
    # Act
    fig, _axes = fr.reproduce(path)
    plt.close("all")
    # Assert
    assert fig is not None


def test_unset_variable_keeps_random_ids(unpinned):
    # Arrange
    paths = (unpinned["a"], unpinned["b"])
    # Act
    ids = {_load(p)["id"] for p in paths}
    # Assert
    assert len(ids) == 2


def test_unset_variable_keeps_local_wall_clock(unpinned):
    # Arrange
    recipe = _load(unpinned["a"])
    # Act
    created = str(recipe["created"])
    # Assert
    assert not created.endswith("+00:00")
