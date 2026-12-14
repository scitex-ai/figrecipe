#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducible recipe stamps via ``SOURCE_DATE_EPOCH``.

A recipe carries a creation time (``created``), a time per recorded call
(``timestamp``) and a figure id (``id``). By default these are the wall
clock and a random id, so redrawing an unchanged figure rewrites its recipe.
When the standard reproducible-builds variable ``SOURCE_DATE_EPOCH`` is set
(https://reproducible-builds.org/specs/source-date-epoch/), the stamps come
from that fixed time and an auto-generated id comes from the recipe content,
so the same script writes a byte-identical recipe on every run.

Unset (or empty) leaves the default behaviour untouched.
"""

import hashlib
import os
import re
from datetime import datetime, timezone
from typing import Iterable, Optional

ENV_VAR = "SOURCE_DATE_EPOCH"

_DIGITS = re.compile(r"[0-9]+")


def source_date_epoch() -> Optional[int]:
    """Return ``SOURCE_DATE_EPOCH`` as seconds since the epoch, or ``None``.

    ``None`` when the variable is unset or empty. A malformed value (anything
    but ASCII decimal digits) raises ``ValueError``: the spec allows a build
    to stop on it, and silently falling back to the clock would quietly break
    the reproducibility the variable was set to ask for.
    """
    raw = os.environ.get(ENV_VAR)
    if raw is None or raw == "":
        return None
    if not _DIGITS.fullmatch(raw):
        raise ValueError(
            f"{ENV_VAR}={raw!r} is malformed: it must be an integer number of "
            f"seconds since 1970-01-01T00:00:00Z (the output of `date +%s`)."
        )
    value = int(raw)
    if value > 2**63 - 1:
        raise ValueError(f"{ENV_VAR}={raw!r} is out of range [0, 2**63-1].")
    return value


def is_reproducible() -> bool:
    """True when ``SOURCE_DATE_EPOCH`` is set to a valid value."""
    return source_date_epoch() is not None


def now_isoformat() -> str:
    """ISO-8601 time stamp for a recipe.

    The UTC time of ``SOURCE_DATE_EPOCH`` when it is set, otherwise the local
    wall clock exactly as before (``datetime.now().isoformat()``).
    """
    epoch = source_date_epoch()
    if epoch is None:
        return datetime.now().isoformat()
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()


def content_figure_id(text: str, files: Iterable = ()) -> str:
    """Deterministic ``fig_<8 hex>`` id from recipe text and its data files.

    *text* is the serialized recipe with its id blanked; *files* are the data
    files the recipe references, hashed by content (in the given order) so two
    figures that differ only in filed data still get different ids.
    """
    digest = hashlib.sha256(text.encode("utf-8"))
    for f in files:
        digest.update(b"\0")
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
    return f"fig_{digest.hexdigest()[:8]}"


__all__ = [
    "ENV_VAR",
    "content_figure_id",
    "is_reproducible",
    "now_isoformat",
    "source_date_epoch",
]
