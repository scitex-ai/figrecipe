#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One drawing at a time, and in a host not for too long.

matplotlib keeps its settings (``rcParams``), its open figures and figrecipe's
loaded style once per process. Two figures drawn at the same time would use
each other's settings, so everything that draws takes a turn here. A turn can
be taken again inside itself.

In a host a turn has a working limit. When it is over, the drawing is stopped
where it is, its figures are closed, the settings are put back and the turn is
free; the person reads that the figure took too long. Python stops between two
of its own steps, so one long call into compiled code (numpy, the Agg
renderer, a font) is stopped only when that call returns. The limits in
``_limits`` keep such calls short.
"""

import ctypes
import os
import threading
from collections import deque
from contextlib import contextmanager
from typing import Iterator, Optional

from ._hosting import HostRefusal, is_hosted


class _Queue:
    """A lock that serves in the order of arrival and can be taken again.

    ``threading.RLock`` lets whoever asks at the right moment pass, so someone
    drawing many figures could keep another person waiting.
    """

    def __init__(self):
        self._changed = threading.Condition()
        self._waiting = deque()
        self._owner = None
        self._depth = 0

    def acquire(self, timeout: Optional[float] = None) -> bool:
        me = threading.get_ident()
        with self._changed:
            if self._owner == me:
                self._depth += 1
                return True
            ticket = object()
            self._waiting.append(ticket)

            def is_my_turn():
                return self._owner is None and self._waiting[0] is ticket

            try:
                if not self._changed.wait_for(is_my_turn, timeout):
                    return False
                self._owner, self._depth = me, 1
                return True
            finally:
                self._waiting.remove(ticket)
                self._changed.notify_all()

    def release(self) -> None:
        with self._changed:
            self._depth -= 1
            if self._depth == 0:
                self._owner = None
                self._changed.notify_all()

    def is_mine(self) -> bool:
        return self._owner == threading.get_ident()


LOCK = _Queue()

#: How long a request in a host waits for its turn.
MAX_WAIT_SECONDS = 60.0
#: How long one turn in a host may work, unless the host says otherwise with
#: ``FIGRECIPE_MAX_DRAW_SECONDS`` (a Django setting or an environment variable).
MAX_DRAW_SECONDS = 30.0
#: Python loses a stop that arrives in a finalizer, so it is sent again until the
#: turn ends. The time between leaves room to clean up.
_GRACE_SECONDS = 1.0


class HostBusy(HostRefusal):
    """Other figures are being drawn; asking again later works."""

    status = 503

    def __init__(self):
        super().__init__(
            "Other figures are being drawn right now. Please try again in a moment."
        )


class HostTookTooLong(HostRefusal):
    """One figure used up the working time of a turn."""

    def __init__(self, seconds: float):
        super().__init__(
            f"This figure took longer than {seconds:g} seconds to draw, so it was "
            "stopped. Give it less data, fewer panels or simpler elements, or "
            "draw it on your own computer."
        )


class _Stop(BaseException):
    """Ends the work of a turn from outside.

    Not an ``Exception``: the many places that go on after a call that failed
    must not go on after this.
    """


def max_draw_seconds() -> float:
    """The working limit of a turn; 0 or less means none."""
    import sys

    value = os.environ.get("FIGRECIPE_MAX_DRAW_SECONDS")
    conf = sys.modules.get("django.conf")
    if conf is not None and conf.settings.configured:
        value = getattr(conf.settings, "FIGRECIPE_MAX_DRAW_SECONDS", value)
    try:
        return MAX_DRAW_SECONDS if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return MAX_DRAW_SECONDS


def _send(thread: int, stop) -> None:
    ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_ulong(thread), ctypes.py_object(stop) if stop else None
    )


class _Watch:
    """Stops the thread that holds a turn when its time is over.

    ``end`` and the stop are decided under one lock: after ``end`` returned,
    nothing is sent any more and nothing sent before is still on its way.
    """

    def __init__(self, seconds: float):
        self.seconds = seconds
        self.stopped = False
        self._thread = threading.get_ident()
        self._over = threading.Event()
        self._lock = threading.Lock()

    def start(self) -> None:
        if self.seconds > 0:
            threading.Thread(
                target=self._run, name="figrecipe-turn-watch", daemon=True
            ).start()

    def _run(self) -> None:
        wait = self.seconds
        while not self._over.wait(wait):
            with self._lock:
                if self._over.is_set():
                    return
                self.stopped = True
                _send(self._thread, _Stop)
            wait = _GRACE_SECONDS

    def end(self) -> None:
        with self._lock:
            self._over.set()
            if self.stopped:
                _send(self._thread, None)


def _finish(watch: _Watch) -> None:
    """End a watch, also when its stop arrives at this very moment."""
    while True:
        try:
            watch.end()
            return
        except _Stop:
            continue


@contextmanager
def _watched() -> Iterator[None]:
    """The work of an outermost turn in a host, with its time limit."""
    from matplotlib import _pylab_helpers

    watch = _Watch(max_draw_seconds())
    before = set(_pylab_helpers.Gcf.figs)
    try:
        try:
            watch.start()
            yield
        finally:
            _finish(watch)
    except _Stop:
        _finish(watch)
        import matplotlib.pyplot as plt

        for number in set(_pylab_helpers.Gcf.figs) - before:
            plt.close(number)
        raise HostTookTooLong(watch.seconds) from None


@contextmanager
def turn() -> Iterator[None]:
    """Wait for the turn to draw and hold it for the block."""
    outermost = is_hosted() and not LOCK.is_mine()
    if not LOCK.acquire(MAX_WAIT_SECONDS if is_hosted() else None):
        raise HostBusy()
    try:
        if outermost:
            with _settings_restored(), _watched():
                yield
        else:
            yield
    finally:
        LOCK.release()


@contextmanager
def _settings_restored() -> Iterator[None]:
    """Put matplotlib's settings and figrecipe's loaded style back."""
    import matplotlib as mpl

    from ..styles import _style_loader as loader

    before = (loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME)
    with mpl.rc_context():
        try:
            yield
        finally:
            if is_hosted() and loader._STYLE_CACHE is not before[0]:
                from ..styles._color_resolver import invalidate_cache

                loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME = before
                invalidate_cache()


@contextmanager
def drawing() -> Iterator[None]:
    """A turn that leaves the process as it found it, also after an error.

    Restores matplotlib's settings and, in a host, figrecipe's loaded style.
    """
    with turn(), _settings_restored():
        yield


__all__ = [
    "LOCK",
    "HostBusy",
    "HostTookTooLong",
    "drawing",
    "max_draw_seconds",
    "turn",
]

# EOF
