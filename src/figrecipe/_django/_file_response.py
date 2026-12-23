#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How the editor hands out a project file.

The editor shares its web address with the host's own pages, and a project
file is whatever its author put in it. So only plain picture types open in the
browser. Every other file is a download, with a type no page can run. The
viewer panes still work: ``<img>``, ``<audio>``, ``<video>`` and the PDF viewer
read a file by address and do not look at the disposition.
"""

import mimetypes
from pathlib import Path

from .._utils._optional import missing_extra

try:
    from django.http import FileResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

INLINE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
SVG_TYPE = "image/svg+xml"
#: Shown as a picture an SVG needs its own styles; it needs nothing else.
CONTENT_POLICY = "sandbox; default-src 'none'; style-src 'unsafe-inline'"

_VIEWER_TYPES = ("application/pdf", "text/plain", "text/csv")


def _download_type(name: str) -> str:
    guess = mimetypes.guess_type(name)[0] or ""
    if guess == SVG_TYPE or guess in _VIEWER_TYPES:
        return guess
    if guess.startswith(("audio/", "video/")):
        return guess
    return "application/octet-stream"


def file_response(stream, name: str) -> FileResponse:
    """Answer with an open project file."""
    name = Path(name).name
    inline = INLINE_TYPES.get(Path(name).suffix.lower())
    response = FileResponse(
        stream,
        as_attachment=inline is None,
        filename=name,
        content_type=inline or _download_type(name),
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = CONTENT_POLICY
    return response


__all__ = ["CONTENT_POLICY", "INLINE_TYPES", "file_response"]

# EOF
