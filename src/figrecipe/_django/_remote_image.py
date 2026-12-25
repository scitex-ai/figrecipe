#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch an image from a public web address, and nothing else.

The editor process makes the request, so only addresses that are public for
everyone are allowed. ``scitex_web.public_fetch`` sees to that, and to the time
and the size.

Whatever goes wrong, the caller gets :class:`ImageUnavailable` with one text.
The reason is for the server's log.
"""

from io import BytesIO
from typing import Sequence

from .._utils._optional import missing_extra

MAX_BYTES = 20_000_000
MAX_SECONDS = 20.0
MAX_PIXELS = 50_000_000
WEB_FORMATS = ("PNG", "JPEG", "WEBP", "GIF")
#: What a person may drop on the canvas from their own disk.
FILE_FORMATS = WEB_FORMATS + ("BMP", "TIFF")

UNAVAILABLE = (
    "The image could not be added from this address. Use the public http or "
    "https address of a PNG, JPEG, WebP or GIF image, or drop the image file "
    "here instead."
)

class ImageUnavailable(ValueError):
    """The image cannot be used; ``str()`` is :data:`UNAVAILABLE`."""

    def __init__(self):
        super().__init__(UNAVAILABLE)


def fetch_public(url: str, *, seconds: float = MAX_SECONDS, **seams) -> bytes:
    """The bytes of the image at ``url``. ``seams`` are given by tests."""
    try:
        import requests
        from scitex_web import public_fetch
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "image/*",
        "Accept-Encoding": "identity",
    }
    try:
        answer = public_fetch.fetch_public(
            url,
            max_bytes=MAX_BYTES,
            timeout=seconds,
            seconds=seconds,
            headers=headers,
            **seams,
        )
        if answer.status != 200:
            raise ValueError(f"status {answer.status}")
    except (ValueError, public_fetch.BodyRefused, requests.RequestException) as exc:
        raise ImageUnavailable() from exc
    return answer.body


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
    "read_image",
]

# EOF
