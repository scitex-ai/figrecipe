#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Picture files a figure is made of, opened like every other project file."""

import io
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Union

from .._utils._optional import missing_extra
from ._hosting import HostRefusal, is_hosted
from ._project_files import open_named
from ._size import MAX_COMPOSED_PIXELS, check_pixels

#: What a host reads. Other formats may need a program of their own.
FORMATS = ("PNG", "JPEG", "TIFF", "BMP", "GIF", "WEBP")


@contextmanager
def open_picture(path: Union[str, Path]) -> Iterator[Any]:
    """The picture as a PIL image; an SVG is drawn first."""
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    path = Path(path)
    with open_named(path) as stream:
        if path.suffix.lower() == ".svg":
            content = stream.read()
            stream = io.BytesIO(_draw_svg(content, path))
        with Image.open(stream, formats=FORMATS if is_hosted() else None) as image:
            check_pixels(*image.size, limit=MAX_COMPOSED_PIXELS)
            yield image


def _draw_svg(content: bytes, path: Path) -> bytes:
    try:
        import cairosvg
    except ImportError as exc:
        raise ImportError(
            "cairosvg is required for SVG support. Install with: pip install cairosvg"
        ) from exc
    if not is_hosted():
        return cairosvg.svg2png(bytestring=content, url=str(path))
    from types import SimpleNamespace

    from cairosvg.helpers import node_format
    from cairosvg.parser import Tree
    from cairosvg.surface import PNGSurface

    tree = Tree(bytestring=content, url_fetcher=_own_content)
    for part in tree.xml_tree.iter():
        if str(part.tag).endswith("style") and "@import" in (part.text or "").lower():
            _own_content("@import", "text/css")
    page = SimpleNamespace(dpi=96, font_size=16, context_width=0, context_height=0)
    width, height, box = node_format(page, tree)
    check_pixels(
        width or (box[2] if box else 0),
        height or (box[3] if box else 0),
        limit=MAX_COMPOSED_PIXELS,
    )
    output = io.BytesIO()
    PNGSurface(tree, output, 96).finish()
    return output.getvalue()


def _own_content(url: str, resource_type: str) -> bytes:
    """In a host an SVG shows what is inside it, no other file or address."""
    from cairosvg.url import fetch

    if url.startswith("data:"):
        return fetch(url, resource_type)
    raise HostRefusal(
        "This SVG uses another file. Embed it in the SVG, or save the SVG as PNG."
    )


__all__ = ["FORMATS", "open_picture"]

# EOF
