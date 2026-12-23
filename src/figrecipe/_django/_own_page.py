#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The local editor answers its own page.

The local editor has no sign-in, so it takes instructions only from the page
it served itself (and from programs, which send no browser headers). Inside a
host, sign-in and CSRF protection do this work instead.
"""

from typing import Optional
from urllib.parse import urlsplit

from .api_policy import SAFE_METHODS, requires_write

_THIS_MACHINE = ("127.0.0.1", "localhost", "::1")


def is_own_request(request, endpoint: str) -> bool:
    """False when another web page asks the local editor to change something."""
    if request.method in SAFE_METHODS and not requires_write(request, endpoint):
        return True
    site = request.headers.get("Sec-Fetch-Site")
    if site is not None:
        return site in ("same-origin", "none")
    origin = request.headers.get("Origin")
    return origin is None or urlsplit(origin).netloc == request.get_host()


def is_local_origin(origin: Optional[str]) -> bool:
    """True for a page on this machine, or for a program that names no page."""
    if origin is None:
        return True
    try:
        parts = urlsplit(origin)
        return parts.scheme in ("http", "https") and parts.hostname in _THIS_MACHINE
    except ValueError:
        return False


__all__ = ["is_local_origin", "is_own_request"]

# EOF
