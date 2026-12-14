#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recipes record the REQUESTED font, never the host-resolved CJK fallback.

The CJK face figrecipe appends to the font chain depends on the fonts a host
can see (a login shell and a CI runner on the same machine differ). Recorded
verbatim, it made the same figure write a different recipe and id per host.
The tests drive two different resolved fallbacks through ``FIGRECIPE_CJK_FONT``
naming two families matplotlib always ships, in fresh processes with
different HOMEs (``env -i``), so no font has to be installed.
"""

import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib as mpl
import pytest
import yaml

import figrecipe as fr
from figrecipe.styles._font_request import (
    CJK_FALLBACK,
    font_environment,
    note_managed,
    requested_fonts,
)
from figrecipe.styles._fonts import CJK_FONT_ENV, reset_cjk_font_cache
from figrecipe.styles._rcparams import apply_recorded_rcparams, capture_rcparams_delta

SRC = str(Path(__file__).resolve().parents[3] / "src")
FALLBACKS = ("DejaVu Serif", "DejaVu Sans Mono")

_SCRIPT = """
import sys
import matplotlib
matplotlib.use("Agg")
import figrecipe as fr
fig, ax = fr.subplots()
ax.plot([0, 1, 2], [2, 0, 1], id="line", label="a")
ax.set_xlabel("t")
ax.legend()
fr.save(fig, sys.argv[1], validate=False, verbose=False)
"""


def _save_in_bare_env(root: Path, cjk: str) -> Path:
    """Save the figure in a fresh ``env -i`` process with its own HOME."""
    home = root / "home"
    home.mkdir(parents=True)
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "PYTHONPATH": SRC,
        "MPLBACKEND": "Agg",
        "SOURCE_DATE_EPOCH": "1700000000",
        CJK_FONT_ENV: cjk,
    }
    out = root / "fig.png"
    subprocess.run(
        [sys.executable, "-c", _SCRIPT, str(out)], env=env, check=True, timeout=300
    )
    return out.with_suffix(".yaml")


@pytest.fixture(scope="module")
def two_hosts(tmp_path_factory):
    root = tmp_path_factory.mktemp("hosts")
    return [_save_in_bare_env(root / f"h{i}", f) for i, f in enumerate(FALLBACKS)]


def _with_cjk_env(value):
    saved = os.environ.get(CJK_FONT_ENV)
    os.environ[CJK_FONT_ENV] = value
    reset_cjk_font_cache()
    yield value
    if saved is None:
        os.environ.pop(CJK_FONT_ENV, None)
    else:
        os.environ[CJK_FONT_ENV] = saved
    reset_cjk_font_cache()


@pytest.fixture
def cjk_serif():
    yield from _with_cjk_env(FALLBACKS[0])


def test_two_resolved_fallbacks_write_byte_identical_recipes(two_hosts):
    # Arrange
    paths = two_hosts
    # Act
    contents = {p.read_bytes() for p in paths}
    # Assert
    assert len(contents) == 1


def test_recipe_records_the_fallback_request_not_a_face(two_hosts):
    # Arrange
    recipe = yaml.safe_load(two_hosts[0].read_text())
    # Act
    family = recipe["figure"]["rcparams"]["font.family"]
    # Assert
    assert family == ["sans-serif", CJK_FALLBACK]


def test_no_resolved_face_is_written_to_the_recipe(two_hosts):
    # Arrange
    text = two_hosts[0].read_text() + two_hosts[1].read_text()
    # Act
    leaked = [f for f in FALLBACKS if f in text]
    # Assert
    assert leaked == []


def test_request_is_recorded_even_without_a_cjk_face():
    # Arrange
    live = note_managed("font.family", ["sans-serif"], None)
    # Act
    recorded = requested_fonts({"font.family": live})
    # Assert
    assert recorded["font.family"] == ["sans-serif", CJK_FALLBACK]


def test_replay_applies_this_hosts_fallback(cjk_serif):
    # Arrange
    recorded = {"font.family": ["sans-serif", CJK_FALLBACK]}
    # Act
    with mpl.rc_context():
        apply_recorded_rcparams(recorded)
        family = list(mpl.rcParams["font.family"])
    # Assert
    assert family == ["sans-serif", cjk_serif]


def test_saved_recipe_replays(two_hosts):
    # Arrange
    path = two_hosts[0]
    # Act
    fig, _ = fr.reproduce(path)
    mpl.pyplot.close("all")
    # Assert
    assert fig is not None


def test_recipe_from_before_the_token_still_loads(two_hosts):
    # Arrange: the old form named the resolved face directly (beside its data)
    old = two_hosts[0].parent / "old.yaml"
    old.write_text(two_hosts[0].read_text().replace(CJK_FALLBACK, "IPAGothic"))
    # Act
    fig, _ = fr.reproduce(old)
    mpl.pyplot.close("all")
    # Assert
    assert fig is not None


def test_old_concrete_font_lists_apply_unchanged():
    # Arrange
    recorded = {"font.family": ["sans-serif", "DejaVu Serif"]}
    # Act
    with mpl.rc_context():
        apply_recorded_rcparams(recorded)
        family = list(mpl.rcParams["font.family"])
    # Assert
    assert family == ["sans-serif", "DejaVu Serif"]


def test_a_user_font_list_is_recorded_verbatim():
    # Arrange
    fr.subplots()
    # Act
    with mpl.rc_context():
        mpl.rcParams["font.family"] = ["serif"]
        delta = capture_rcparams_delta()
    mpl.pyplot.close("all")
    # Assert
    assert delta["font.family"] == ["serif"]


def test_environment_reports_the_resolved_fallback(cjk_serif):
    # Arrange
    expected = cjk_serif
    # Act
    env = font_environment()
    # Assert
    assert env["cjk_fallback"] == expected
