#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One drawing at a time.

matplotlib keeps its settings (``rcParams``), its open figures and figrecipe's
loaded style once per process. Two figures drawn at the same time would use
each other's settings, so everything that draws takes a turn here. A turn can
be taken again inside itself.
"""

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


LOCK = _Queue()

#: How long a request in a host waits for its turn.
MAX_WAIT_SECONDS = 60.0


class HostBusy(HostRefusal):
    """Other figures are being drawn; asking again later works."""

    status = 503

    def __init__(self):
        super().__init__(
            "Other figures are being drawn right now. Please try again in a moment."
        )


@contextmanager
def turn() -> Iterator[None]:
    """Wait for the turn to draw and hold it for the block."""
    if not LOCK.acquire(MAX_WAIT_SECONDS if is_hosted() else None):
        raise HostBusy()
    try:
        yield
    finally:
        LOCK.release()


@contextmanager
def drawing() -> Iterator[None]:
    """A turn that leaves the process as it found it, also after an error.

    Restores matplotlib's settings and, in a host, figrecipe's loaded style.
    """
    import matplotlib as mpl

    from ..styles import _style_loader as loader

    with turn(), mpl.rc_context():
        before = (loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME)
        try:
            yield
        finally:
            now = (loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME)
            if is_hosted() and now[0] is not before[0]:
                from ..styles._color_resolver import invalidate_cache

                loader._STYLE_CACHE, loader._CURRENT_STYLE_NAME = before
                invalidate_cache()


__all__ = ["LOCK", "HostBusy", "drawing", "turn"]

# EOF
