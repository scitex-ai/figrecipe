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
import inspect
import os
import sys
import threading
import time
from collections import deque
from contextlib import _GeneratorContextManager, contextmanager, suppress
from functools import wraps
from typing import Iterator, Optional

from .._logging import get_logger
from ._hosting import HostRefusal, is_hosted


class _Queue:
    """A lock that serves in the order of arrival.

    ``threading.RLock`` lets whoever asks at the right moment pass, so someone
    drawing many figures could keep another person waiting. Whoever has the
    turn does not take it again (see :func:`turn`), so there is no count that
    could be wrong.
    """

    def __init__(self):
        self._changed = threading.Condition()
        self._waiting = deque()
        self._owner = None

    def acquire(self, timeout: Optional[float] = None) -> bool:
        with self._changed:
            ticket = object()
            self._waiting.append(ticket)

            def is_my_turn():
                return self._owner is None and self._waiting[0] is ticket

            try:
                if not self._changed.wait_for(is_my_turn, timeout):
                    return False
                self._owner = threading.get_ident()
                return True
            finally:
                self._waiting.remove(ticket)
                self._changed.notify_all()

    def release(self) -> None:
        with self._changed:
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
#: How soon to look again when the thread must not be stopped right now.
_RETRY_SECONDS = 0.001
#: A stop in these could leave a lock of the process taken for good: the one of
#: the log, of an import, or of a queue.
_LOCKING = (
    "threading.py",
    "logging/__init__.py",
    "<frozen importlib._bootstrap>",
    "weakref.py",
)
#: ``contextlib`` enters and leaves a ``with`` block. A stop on the first line of
#: its ``__exit__`` passes the clean-up of the block by: the turn stays taken, and
#: the person gets the bare stop instead of the sentence of ``HostTookTooLong``.
_LEAVING = ("contextlib.py", os.path.join("_host", "_turn.py"))
#: How soon a stopped turn is looked at again: did it end, or was it left?
_LOOK_SECONDS = 0.02


#: The outermost block of each thread that is in one, by thread.
_BLOCKS = {}


class _Block(_GeneratorContextManager):
    """A ``with`` block of this module that another thread can end, too.

    Since Python 3.13 a stop arrives one step later than it was sent. When the
    work ends in between, that step is the first line of ``__exit__``, which
    is then left without the clean-up. The watch sees that the code around the
    block is gone and calls :meth:`end_from_outside`.
    """

    def __enter__(self):
        thread = threading.get_ident()
        self._first = _BLOCKS.setdefault(thread, self) is self
        self.around = _caller()
        try:
            return super().__enter__()
        except BaseException:
            self._forget(thread)
            raise

    def __exit__(self, *error):
        try:
            return super().__exit__(*error)
        finally:
            self._forget(threading.get_ident())

    def _forget(self, thread):
        if self._first:
            _BLOCKS.pop(thread, None)
        self.around = None

    def is_left(self, thread) -> bool:
        """Whether ``thread`` no longer runs the code around the block."""
        frame = sys._current_frames().get(thread)
        while frame is not None:
            if frame is self.around:
                return False
            frame = frame.f_back
        return True

    def end_from_outside(self, thread) -> None:
        """What ``__exit__`` did not do: run the clean-up of the generators."""
        self._forget(thread)
        with suppress(HostTookTooLong):
            self.gen.close()


def _caller():
    """The frame that has the ``with``: it runs as long as the block does.

    A helper with ``yield`` in its own ``with`` rests while the work runs, so the
    code that uses the helper is taken.
    """
    frame = sys._getframe(2)
    while frame.f_back is not None and (
        frame.f_code.co_flags & inspect.CO_GENERATOR
        or frame.f_code.co_filename.endswith(_LEAVING)
    ):
        frame = frame.f_back
    return frame


def _block(function):
    """``contextmanager`` for a block that is ended also when it is left hard."""

    @wraps(function)
    def helper(*args, **kwargs):
        return _Block(function, args, kwargs)

    return helper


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
    value = os.environ.get("FIGRECIPE_MAX_DRAW_SECONDS")
    conf = sys.modules.get("django.conf")
    if conf is not None and conf.settings.configured:
        value = getattr(conf.settings, "FIGRECIPE_MAX_DRAW_SECONDS", value)
    try:
        return MAX_DRAW_SECONDS if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return MAX_DRAW_SECONDS


def _send(thread: int, stop=_Stop) -> None:
    ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_ulong(thread), ctypes.py_object(stop) if stop else None
    )


def _receive_stop(seconds: float = 5.0) -> None:
    """Leave no stop on its way to this thread.

    A thread has room for one, so the next one that arrives is the last. It is
    withdrawn only when none arrives: after that, Python 3.11 goes on looking for
    it, and never ends when a debugger or coverage is watching.

    It is sent again in every round, because one can get lost. Since Python 3.12
    a garbage collection that is due runs just before the stop is raised. When it
    calls Python code (``threading`` keeps its threads in a ``WeakSet``), the stop
    is raised in there, and Python ignores errors of such a call.
    """
    thread = threading.get_ident()
    end = time.monotonic() + seconds
    try:
        while time.monotonic() < end:
            _send(thread)
    except _Stop:
        return
    if sys.version_info >= (3, 12) or sys.gettrace() is None:
        _send(thread, None)
    get_logger(__name__).critical(
        f"A stop did not arrive within {seconds:g} seconds. The turn is free again. "
        "Please report this with your version of Python."
    )


def _must_not_stop(thread: int) -> bool:
    """True while a thread takes or frees a lock, or enters or leaves a block."""
    frame = sys._current_frames().get(thread)
    return frame is not None and frame.f_code.co_filename.endswith(_LOCKING + _LEAVING)


class _Watch:
    """Stops the thread that holds a turn when its time is over.

    ``end`` and the stop are decided under one lock: after ``end`` returned,
    nothing is sent any more and nothing sent before is still on its way.
    """

    def __init__(self, seconds: float):
        self.seconds = seconds
        self.stopped = False
        self._thread = threading.get_ident()
        self._block = _BLOCKS.get(self._thread)
        self._over = threading.Event()
        self._lock = threading.Lock()

    def start(self) -> None:
        if self.seconds > 0:
            threading.Thread(
                target=self._run, name="figrecipe-turn-watch", daemon=True
            ).start()

    def _run(self) -> None:
        wait, again = self.seconds, 0.0
        while not self._over.wait(wait):
            with self._lock:
                if self._over.is_set():
                    return
                if self.stopped and self._block.is_left(self._thread):
                    break
                if _must_not_stop(self._thread):
                    wait = _RETRY_SECONDS
                    continue
                if time.monotonic() >= again:
                    self.stopped = True
                    _send(self._thread)
                    again = time.monotonic() + _GRACE_SECONDS
            wait = _LOOK_SECONDS
        else:
            return
        _send(self._thread, None)
        self._block.end_from_outside(self._thread)

    def end(self) -> None:
        with self._lock:
            self._over.set()
        if self.stopped:
            _receive_stop()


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
    except BaseException:
        _finish(watch)
        if not watch.stopped:
            raise
        # Stopped, whatever error the interrupted work turned that into.
        import matplotlib.pyplot as plt

        for number in set(_pylab_helpers.Gcf.figs) - before:
            plt.close(number)
        raise HostTookTooLong(watch.seconds) from None


@_block
def turn() -> Iterator[None]:
    """Wait for the turn to draw and hold it for the block.

    Inside a turn this does nothing: the turn is taken before the working
    limit starts and freed after it ended, so a stop never meets the queue.

    Call a function in the block; write no loop there. Python 3.12 and later can
    leave the jump back of a ``while`` outside the ``with`` around it, and a stop
    that arrives at that jump then passes the ``with`` by.
    """
    queue = LOCK
    if queue.is_mine():
        yield
        return
    hosted = is_hosted()
    if not queue.acquire(MAX_WAIT_SECONDS if hosted else None):
        raise HostBusy()
    try:
        if hosted:
            with _settings_restored(), _one_core(), _watched():
                yield
        else:
            yield
    finally:
        queue.release()


_CORES = []


@contextmanager
def _one_core() -> Iterator[None]:
    """Let the linear algebra of numpy use one core, when that can be set.

    On a busy machine its threads wait for each other: a correlation of 20,000
    values took 0.05 seconds on one core and more than a minute on 32. Without
    ``threadpoolctl`` a host sets ``OPENBLAS_NUM_THREADS=1`` itself.
    """
    try:
        from threadpoolctl import ThreadpoolController
    except ImportError:
        yield
        return
    if not _CORES:
        import numpy.linalg  # noqa: F401 - loads the library to be set

        _CORES.append(ThreadpoolController())
    with _CORES[0].limit(limits=1, user_api="blas"):
        yield


@contextmanager
def _settings_restored() -> Iterator[None]:
    """Put matplotlib's settings and figrecipe's loaded style back."""
    import matplotlib as mpl

    from ..styles import _style_loader as loader

    before = (loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME)
    with mpl.rc_context():
        if is_hosted():
            # Every way to draw in a host comes through here: the editor, the
            # API and the tools. Whatever this machine's matplotlibrc says.
            mpl.rcParams["text.usetex"] = False
        try:
            yield
        finally:
            if is_hosted() and loader._STYLE_CACHE is not before[0]:
                from ..styles._color_resolver import invalidate_cache

                loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME = before
                invalidate_cache()


@_block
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
