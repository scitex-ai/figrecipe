#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The render-and-compare check is figrecipe's scratch work, not the run's output.

``fr.save(..., validate=True)`` renders the figure and its replay into a
temporary directory, compares them and deletes the directory. Inside a
scitex-clew session those PNGs used to be recorded as run outputs; once the
directory was gone, ``clew status`` reported the researcher's very first run
as "missing". Only the files the researcher asked for may be recorded.

The bridge-level tests run everywhere; the session test needs scitex-clew and
uses its real in-memory tracker (no store, no mocks).
"""

import tempfile

import matplotlib

matplotlib.use("Agg")

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import figrecipe as fr  # noqa: E402
from figrecipe._serializer._clew import (  # noqa: E402
    collecting_inputs,
    not_recording,
    record_input,
)


def test_not_recording_still_collects_inputs_for_reproduce(tmp_path):
    # Arrange: reproduce() learns its sources by collection, session or not
    source = tmp_path / "recipe.yaml"
    source.write_text("x: 1\n")
    # Act
    with collecting_inputs() as seen, not_recording():
        record_input(source)
    # Assert
    assert seen == [str(source.resolve())]


@pytest.fixture
def outputs_of_a_validated_save(tmp_path):
    """Save a figure with the check on inside a real clew session; return its outputs."""
    provenance = pytest.importorskip("scitex_clew")
    tracker = provenance.start_tracking("figrecipe-validator-not-recorded")
    fig, ax = fr.subplots()
    x = np.linspace(0, 1, 20)
    ax.plot(x, x**2, id="curve")
    try:
        fr.save(fig, tmp_path / "fig.png", validate=True, verbose=False)
        return list(tracker._outputs)
    finally:
        provenance.set_tracker(None)


def test_validated_save_records_the_requested_image(outputs_of_a_validated_save):
    # Arrange
    outputs = outputs_of_a_validated_save
    # Act
    recorded = [o for o in outputs if o.endswith("fig.png")]
    # Assert
    assert recorded


def test_figure_check_records_no_temporary_files_as_run_outputs(
    outputs_of_a_validated_save, tmp_path
):
    # Arrange
    scratch = tempfile.gettempdir()
    # Act
    leaked = [
        o
        for o in outputs_of_a_validated_save
        if o.startswith(scratch) and not o.startswith(str(tmp_path))
    ]
    # Assert
    assert leaked == []
