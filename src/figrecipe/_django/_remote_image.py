#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch an image from a public web address, and nothing else.

The editor process makes the request, so only addresses that are public for
everyone are allowed. The name is looked up once per step, every address it
has must be public, and the connection goes to one of those very addresses.
A redirect is a new step with the same rules. Time and size are limited.

Whatever goes wrong, the caller gets :class:`ImageUnavailable` with one text.
The reason is for the server's log.
"""

import http.client
import ipaddress
import socket
import ssl
import threading
import time
from io import BytesIO
from typing import Callable, Sequence
from urllib.parse import quote, urljoin, urlsplit

from .._utils._optional import missing_extra

MAX_BYTES = 20_000_000
MAX_SECONDS = 20.0
MAX_REDIRECTS = 5
MAX_PIXELS = 50_000_000
WEB_FORMATS = ("PNG", "JPEG", "WEBP", "GIF")
#: What a person may drop on the canvas from their own disk.
FILE_FORMATS = WEB_FORMATS + ("BMP", "TIFF")

UNAVAILABLE = (
    "The image could not be added from this address. Use the public http or "
    "https address of a PNG, JPEG, WebP or GIF image, or drop the image file "
    "here instead."
)

# The only IPv6 range that is routed on the internet ...
_GLOBAL_UNICAST = ipaddress.ip_network("2000::/3")
# ... and the ranges that carry an IPv4 address of any kind inside.
_CARRIERS = tuple(map(ipaddress.ip_network, ("64:ff9b::/96", "2002::/16", "2001::/32")))


class ImageUnavailable(ValueError):
    """The image cannot be used; ``str()`` is :data:`UNAVAILABLE`."""

    def __init__(self):
        super().__init__(UNAVAILABLE)


class _Refused(Exception):
    """The reason, for the log only."""


def is_public(address: str) -> bool:
    """True for an address anyone on the internet can reach."""
    ip = ipaddress.ip_address(address)
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    if ip.version == 6 and (
        ip not in _GLOBAL_UNICAST or any(ip in network for network in _CARRIERS)
    ):
        return False
    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def _address(host: str, port: int, allowed: Callable[[str], bool]) -> str:
    """One address of ``host``; every address it has must be allowed."""
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = [info[4][0] for info in found]
    if not addresses or not all(allowed(address) for address in addresses):
        raise _Refused(f"{host} is not a public address")
    return addresses[0]


class _Connection(http.client.HTTPConnection):
    """HTTP to an address that was already looked up and checked."""

    def __init__(self, scheme, host, port, address, timeout):
        super().__init__(host, port, timeout=timeout)
        self.default_port = 443 if scheme == "https" else 80
        self._scheme = scheme
        self._address = address
        # ``self.sock`` is dropped as soon as the headers are read.
        self._link = None

    def connect(self):
        self.sock = socket.create_connection((self._address, self.port), self.timeout)
        self._link = self.sock
        if self._scheme == "https":
            context = ssl.create_default_context()
            self.sock = context.wrap_socket(self.sock, server_hostname=self.host)
            self._link = self.sock

    def stop(self):
        """End a transfer that takes too long, whatever it is waiting for."""
        try:
            self._link.shutdown(socket.SHUT_RDWR)
        except (AttributeError, OSError):
            pass


def _step(url: str, deadline: float, allowed) -> tuple:
    """One request: ``(body, "")`` or ``(b"", next address)``."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise _Refused(f"not a web address: {parts.scheme!r}")
    host = parts.hostname.encode("idna").decode("ascii")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    address = _address(host, port, allowed)
    left = deadline - time.monotonic()
    if left <= 0:
        raise _Refused("out of time")
    connection = _Connection(parts.scheme, host, port, address, left)
    timer = threading.Timer(left, connection.stop)
    timer.daemon = True
    timer.start()
    try:
        path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
        query = quote(parts.query, safe="/%:@!$&'()*+,;=~-._?")
        headers = {"User-Agent": "Mozilla/5.0", "Accept": "image/*"}
        headers["Accept-Encoding"] = "identity"
        target = f"{path}?{query}" if query else path
        connection.request("GET", target, headers=headers)
        response = connection.getresponse()
        if response.status in (301, 302, 303, 307, 308):
            location = response.getheader("Location")
            if not location:
                raise _Refused("redirect without a target")
            return b"", urljoin(url, location)
        if response.status != 200:
            raise _Refused(f"status {response.status}")
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise _Refused("too large")
        if time.monotonic() >= deadline:
            raise _Refused("out of time")
        return body, ""
    finally:
        timer.cancel()
        connection.close()


def fetch_public(
    url: str,
    *,
    seconds: float = MAX_SECONDS,
    allowed: Callable[[str], bool] = is_public,
) -> bytes:
    """The bytes at ``url``. ``allowed`` decides which addresses may be used."""
    deadline = time.monotonic() + seconds
    try:
        for _ in range(MAX_REDIRECTS + 1):
            body, url = _step(url, deadline, allowed)
            if not url:
                return body
        raise _Refused("too many redirects")
    except (_Refused, OSError, ValueError, http.client.HTTPException) as exc:
        raise ImageUnavailable() from exc


def read_image(content: bytes, formats: Sequence[str] = WEB_FORMATS):
    """Decode ``content`` as one of ``formats`` into an array."""
    import numpy as np

    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    with Image.open(BytesIO(content), formats=list(formats)) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("The image has too many pixels")
        return np.array(image)


__all__ = [
    "FILE_FORMATS",
    "ImageUnavailable",
    "UNAVAILABLE",
    "fetch_public",
    "is_public",
    "read_image",
]

# EOF
