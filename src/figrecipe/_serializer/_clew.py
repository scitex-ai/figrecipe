#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Loosely-coupled scitex-clew provenance recording for figrecipe I/O.

figrecipe records the recipe + data files it writes/reads with scitex-clew
WHEN clew is installed and a ``@stx.session`` is active, so figures and
compositions become nodes in the Clew provenance DAG: a composed figure's
recipe -> its source panel recipes/data -> ... -> raw data. This is what keeps
the provenance chain connected through composition.

Loosely coupled, leaf-respecting (scitex-clew depends on nothing; producers opt
in): clew is reached via scitex-dev's ``try_import_optional`` -- if clew (or
scitex-dev) is absent, or no session is active, every call is a no-op.
Recording is best-effort *observability*; a failure here is logged at debug and
never breaks figrecipe's real save/load (which stays fail-loud on data errors).
"""

from __future__ import annotations

import contextvars
import inspect
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional, Tuple, Union

from .._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

_logger = slogging.getLogger(__name__)

# Active ``derived_from`` declaration for outputs recorded in this context.
_DECLARED: contextvars.ContextVar[Optional[Tuple[str, ...]]] = contextvars.ContextVar(
    "figrecipe_clew_declared", default=None
)
# Collector for the files figrecipe reads (see ``collecting_inputs``).
_COLLECTED: contextvars.ContextVar[Optional[List[str]]] = contextvars.ContextVar(
    "figrecipe_clew_collected", default=None
)
# True inside :func:`not_recording`: figrecipe's own scratch I/O (e.g. the
# render-and-compare check that writes and deletes temporary PNGs) is not the
# researcher's run and must not become clew inputs/outputs of it.
_SUPPRESSED: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "figrecipe_clew_suppressed", default=False
)


def _active_tracker():
    """Return scitex-clew's active-session tracker, or None (no-op safe).

    None inside :func:`not_recording`, so every recording call is a no-op there.
    """
    if _SUPPRESSED.get():
        return None
    try:
        from scitex_dev import try_import_optional

        clew = try_import_optional("scitex_clew")
        if clew is None:
            return None
        return clew.get_tracker()
    except Exception as exc:  # optional path: clew/scitex-dev unavailable
        _logger.debug("figrecipe: scitex-clew unavailable (%s)", exc)
        return None


def is_tracking() -> bool:
    """True when a scitex-clew session is active (best-effort, never raises)."""
    return _active_tracker() is not None


def _is_staged(path: Union[str, Path]) -> bool:
    """True for a file in the staging folder of ``stx.io.save``.

    scitex-io lets a figure write into a temporary ``.figrecipe-*`` folder and
    moves the files to their place afterwards. The place is what scitex-io
    reports; the staged path is gone when the run ends, so recording it too
    made clew call the run incomplete.
    """
    return any(part.startswith(".figrecipe-") for part in Path(path).parent.parts)


def record_output(path: Union[str, Path]) -> None:
    """Record ``path`` as a clew output of the active session (best-effort).

    Inside :func:`declaring`, the output is recorded with that
    ``derived_from`` declaration (clew's level-2 minimal slice). A clew too
    old to accept a declaration records the output undeclared.
    """
    if _is_staged(path):
        return
    tracker = _active_tracker()
    if tracker is None:
        return
    declared = _DECLARED.get()
    try:
        if declared is not None and _accepts_derived_from(tracker):
            tracker.record_output(str(path), derived_from=list(declared))
        else:
            tracker.record_output(str(path))
    except Exception as exc:  # never break the real save
        _logger.debug("figrecipe: clew record_output(%s) failed: %s", path, exc)


def record_environment(extra: dict) -> None:
    """Merge ``extra`` into the active clew run's metadata (best-effort).

    For host state a file must not carry (e.g. which font this host resolved
    for a recipe's requested one): it belongs to the run, beside the run's
    other environment facts, not to the committed output. List values extend
    what the run already holds. No-op without an active session.
    """
    tracker = _active_tracker()
    if tracker is None:
        return
    try:
        from scitex_dev import try_import_optional

        clew = try_import_optional("scitex_clew")
        clew.get_db().merge_run_metadata(tracker.session_id, extra)
    except Exception as exc:  # never break the real save
        _logger.debug("figrecipe: clew record_environment failed: %s", exc)


def _final_place(staged: Path) -> Path:
    """``staged`` without its staging folder: the innermost one is ours."""
    at = max(i for i, p in enumerate(staged.parts) if p.startswith(".figrecipe-"))
    return Path(*staged.parts[:at], *staged.parts[at + 1 :])


def record_font_environment(recipe: Union[str, Path]) -> None:
    """Record which fonts this host resolved for ``recipe`` in the clew run.

    The recipe itself records only the requested fonts (so it is the same on
    every host); the resolved faces, which can change the rendered image when
    their glyph ranges are used, are provenance of THIS run. Appended to the
    run metadata list ``figrecipe_fonts``. No-op without an active session.
    """
    if _active_tracker() is None:
        return
    try:
        from ..styles._font_request import font_environment

        recipe = Path(os.path.realpath(str(recipe)))
        if _is_staged(recipe):  # name the place it is moved to
            recipe = _final_place(recipe)
        entry = {"recipe": str(recipe), **font_environment()}
    except Exception as exc:  # never break the real save
        _logger.debug("figrecipe: font environment unavailable: %s", exc)
        return
    record_environment({"figrecipe_fonts": [entry]})


def _accepts_derived_from(tracker) -> bool:
    try:
        params = inspect.signature(tracker.record_output).parameters
    except (TypeError, ValueError):
        return False
    return "derived_from" in params


@contextmanager
def declaring(sources: Optional[List[str]]) -> Iterator[None]:
    """Record every figrecipe output in this block as derived from ``sources``.

    ``None`` leaves outputs undeclared (clew keeps every input of the run).
    """
    token = _DECLARED.set(None if sources is None else tuple(sources))
    try:
        yield
    finally:
        _DECLARED.reset(token)


@contextmanager
def not_recording() -> Iterator[None]:
    """Record nothing with clew in this block (figrecipe-internal scratch I/O).

    The figure check renders the figure and its replay into a temporary
    directory, compares them and deletes the directory. Recorded as outputs,
    those files would make the researcher's run fail verification with
    "missing" outputs the moment the check finished. Input collection for
    ``reproduce`` is unaffected (it does not depend on a session).
    """
    token = _SUPPRESSED.set(True)
    try:
        yield
    finally:
        _SUPPRESSED.reset(token)


@contextmanager
def collecting_inputs() -> Iterator[List[str]]:
    """Collect the resolved path of every file figrecipe reads in this block.

    Collection does not depend on an active clew session: it is how
    ``reproduce`` learns exactly which files a figure was rebuilt from.
    """
    seen: List[str] = []
    token = _COLLECTED.set(seen)
    try:
        yield seen
    finally:
        _COLLECTED.reset(token)


def collect_input(path: Union[str, Path]) -> None:
    """Collect a resolved path for the current operation without logging it."""
    collected = _COLLECTED.get()
    if collected is not None:
        real = os.path.realpath(str(path))
        if real not in collected:
            collected.append(real)


def record_input(path: Union[str, Path]) -> None:
    """Record ``path`` as a clew input of the active session (best-effort).

    clew auto-links the session(s) that produced ``path`` as parents, which is
    what connects a composed figure to its source panels.
    """
    collect_input(path)
    tracker = _active_tracker()
    if tracker is None:
        return
    try:
        tracker.record_input(str(path))
    except Exception as exc:  # never break the real load
        _logger.debug("figrecipe: clew record_input(%s) failed: %s", path, exc)


__all__ = [
    "collecting_inputs",
    "declaring",
    "not_recording",
    "record_environment",
    "record_font_environment",
    "record_input",
    "record_output",
]

# EOF
