#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SOURCE_DATE_EPOCH parsing and the reproducible recipe stamps."""

import os
from datetime import datetime

import pytest

from figrecipe._utils._reproducible import (
    content_figure_id,
    now_isoformat,
    source_date_epoch,
)

VAR = "SOURCE_DATE_EPOCH"


def _env(value):
    """Set (or, for None, unset) the variable; restore it afterwards."""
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


@pytest.fixture
def epoch_unset():
    yield from _env(None)


@pytest.fixture
def epoch_empty():
    yield from _env("")


@pytest.fixture
def epoch_set():
    yield from _env("1700000000")


@pytest.fixture(params=["abc", "-1", "1.5", " 1700000000", "1e9"])
def epoch_malformed(request):
    yield from _env(request.param)


@pytest.fixture
def epoch_too_large():
    yield from _env(str(2**63))


def test_unset_variable_reads_as_none(epoch_unset):
    # Arrange
    expected = None
    # Act
    value = source_date_epoch()
    # Assert
    assert value is expected


def test_unset_variable_stamps_the_wall_clock(epoch_unset):
    # Arrange
    before = datetime.now()
    # Act
    stamp = datetime.fromisoformat(now_isoformat())
    # Assert
    assert abs((stamp - before).total_seconds()) < 60


def test_empty_variable_reads_as_unset(epoch_empty):
    # Arrange
    expected = None
    # Act
    value = source_date_epoch()
    # Assert
    assert value is expected


def test_set_variable_is_parsed_as_seconds(epoch_set):
    # Arrange
    expected = 1700000000
    # Act
    value = source_date_epoch()
    # Assert
    assert value == expected


def test_set_variable_stamps_its_utc_time(epoch_set):
    # Arrange
    expected = "2023-11-14T22:13:20+00:00"
    # Act
    stamp = now_isoformat()
    # Assert
    assert stamp == expected


def test_malformed_variable_raises(epoch_malformed):
    # Arrange
    reader = source_date_epoch
    # Act
    # Assert
    with pytest.raises(ValueError, match=VAR):
        reader()


def test_out_of_range_variable_raises(epoch_too_large):
    # Arrange
    reader = source_date_epoch
    # Act
    # Assert
    with pytest.raises(ValueError, match="out of range"):
        reader()


def test_content_id_is_stable_for_the_same_text():
    # Arrange
    text = "figrecipe: '1.0'\n"
    # Act
    ids = {content_figure_id(text) for _ in range(3)}
    # Assert
    assert len(ids) == 1


def test_content_id_differs_for_different_text():
    # Arrange
    texts = ("a: 1\n", "a: 2\n")
    # Act
    ids = {content_figure_id(t) for t in texts}
    # Assert
    assert len(ids) == 2


def test_content_id_differs_for_different_data_files(tmp_path):
    # Arrange
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_text("1,2\n")
    b.write_text("1,3\n")
    # Act
    ids = {content_figure_id("x", [a]), content_figure_id("x", [b])}
    # Assert
    assert len(ids) == 2


def test_content_id_has_the_figure_id_shape():
    # Arrange
    text = "x"
    # Act
    fig_id = content_figure_id(text)
    # Assert
    assert fig_id.startswith("fig_") and len(fig_id) == len("fig_") + 8
