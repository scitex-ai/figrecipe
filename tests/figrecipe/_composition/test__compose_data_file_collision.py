#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Composing panels whose data files share a name must keep each panel's data.

Single-panel source recipes write their arrays without a panel prefix, so two
panels that each draw one ``barh`` both hold ``barh_000_width.csv``. The
composed recipe used to link every source file into ``<stem>_data/`` by its
bare name: the second link replaced the first, both panels pointed at the same
file, and replaying the composed recipe drew panel B's widths against panel A's
categories -- "shape mismatch" and a failed reproducibility check. Found while
dog-fooding a paper figure (memory budget next to start-up phases).
"""

import matplotlib

matplotlib.use("Agg")

import pytest
import yaml

import figrecipe as fr


def _save_barh_panel(path, categories, widths):
    fig, ax = fr.subplots(axes_width_mm=40, axes_height_mm=28)
    ax.barh(categories, widths)
    fr.save(fig, path, validate=False, verbose=False)


@pytest.fixture
def composed_recipe(tmp_path):
    """Compose two categorical barh panels with different category counts."""
    fr.load_style("SCITEX")
    _save_barh_panel(
        tmp_path / "memory.png", ["Weights", "Activation", "KV cache"], [10, 20, 30]
    )
    _save_barh_panel(tmp_path / "startup.png", ["Load", "Init"], [5, 7])
    fig, _ = fr.compose(
        sources={
            (0, 0): str(tmp_path / "memory.yaml"),
            (0, 1): str(tmp_path / "startup.yaml"),
        }
    )
    out = tmp_path / "composed.png"
    fr.save(fig, out, validate=False, verbose=False)
    return tmp_path / "composed.yaml"


def _width_refs(recipe_path):
    data = yaml.safe_load(recipe_path.read_text())
    refs = []
    for ax_key in sorted(data["axes"]):
        for call in data["axes"][ax_key]["calls"]:
            if call["function"] == "barh":
                refs += [a["data"] for a in call["args"] if a["name"] == "width"]
    return refs


def test_each_panel_references_its_own_data_file(composed_recipe):
    # Arrange
    refs = _width_refs(composed_recipe)
    # Act
    distinct = len(set(refs))
    # Assert
    assert distinct == 2


def test_composed_categorical_bars_replay_with_their_own_widths(composed_recipe):
    # Arrange
    fig, axes = fr.reproduce(composed_recipe)
    # Act
    widths = [[p.get_width() for p in ax._ax.patches] for ax in axes]
    # Assert
    assert widths == [[10, 20, 30], [5, 7]]


def test_composed_categorical_bars_pass_reproducibility_validation(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    _save_barh_panel(
        tmp_path / "a.png", ["Weights", "Activation", "KV cache"], [1, 2, 3]
    )
    _save_barh_panel(tmp_path / "b.png", ["Load", "Init"], [4, 5])
    fig, _ = fr.compose(
        sources={(0, 0): str(tmp_path / "a.yaml"), (0, 1): str(tmp_path / "b.yaml")}
    )
    # Act
    result = fr.save(fig, tmp_path / "ab.png", validate=True, verbose=False)
    # Assert
    assert result is not None
