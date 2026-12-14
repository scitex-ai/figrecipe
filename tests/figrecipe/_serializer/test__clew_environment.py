#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The host-resolved fonts of a save go to the clew run, not the recipe.

A recipe records only the requested fonts, so it is the same on every host.
Which faces this host resolved (they can change the rendered image when their
glyph ranges are used) is provenance of the run: inside a scitex-clew session
``save_recipe`` merges it into the run metadata under ``figrecipe_fonts``.
Uses scitex-clew's real tracker and store; skipped where clew is absent.
"""

import os
import uuid

import matplotlib

matplotlib.use("Agg")

import pytest

import figrecipe as fr
from figrecipe.styles._fonts import CJK_FONT_ENV, reset_cjk_font_cache

FALLBACK = "DejaVu Serif"


@pytest.fixture
def run_metadata(tmp_path):
    """Save one figure inside a real clew session; return the run's metadata."""
    clew = pytest.importorskip("scitex_clew")
    if not os.environ.get("SCITEX_STORE_DSN"):
        pytest.skip("needs a clew store: set SCITEX_STORE_DSN to a throwaway one")
    saved = os.environ.get(CJK_FONT_ENV)
    os.environ[CJK_FONT_ENV] = FALLBACK
    reset_cjk_font_cache()
    tracker = clew.start_tracking(f"figrecipe-font-env-{uuid.uuid4().hex[:8]}")
    try:
        fig, ax = fr.subplots()
        ax.plot([0, 1], [1, 0], id="line")
        fr.save(fig, tmp_path / "fig.png", validate=False, verbose=False)
        yield clew.get_db().get_run(tracker.session_id)["metadata"], tmp_path
    finally:
        clew.set_tracker(None)
        if saved is None:
            os.environ.pop(CJK_FONT_ENV, None)
        else:
            os.environ[CJK_FONT_ENV] = saved
        reset_cjk_font_cache()


def _entry(metadata, tmp_path):
    import json

    meta = json.loads(metadata) if isinstance(metadata, str) else metadata
    recipe = os.path.realpath(str(tmp_path / "fig.yaml"))
    return next(e for e in meta["figrecipe_fonts"] if e["recipe"] == recipe)


def test_run_metadata_holds_the_resolved_cjk_fallback(run_metadata):
    # Arrange
    metadata, tmp_path = run_metadata
    # Act
    entry = _entry(metadata, tmp_path)
    # Assert
    assert entry["cjk_fallback"] == FALLBACK


def test_recipe_itself_does_not_hold_the_resolved_face(run_metadata):
    # Arrange
    _metadata, tmp_path = run_metadata
    # Act
    text = (tmp_path / "fig.yaml").read_text()
    # Assert
    assert FALLBACK not in text
