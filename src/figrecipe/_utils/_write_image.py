#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write a PIL image to a file without opening the file for reading.

``PIL.Image.save(path)`` opens ``path`` with mode ``"w+b"`` (read-write).
Inside a Clew session, a read-write open of an existing file is recorded as
a read, hashed before the new bytes land: re-saving a figure made it an
input of the run that rewrote it. Encoding into memory and writing with
``"wb"`` keeps the file a pure output.

Scratch images (the reproducibility check renders the figure and its replay to
a temporary directory, compares the pixels and deletes both) do not need the
smallest possible file. PNG is lossless at every zlib level, so inside
:func:`scratch_png_encoding` PNGs are written with fast compression: the same
pixels, more bytes, a fraction of the encode time. Files the user keeps are
never written inside that block, so their bytes do not change.
"""

import contextvars
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from typing import Iterator, Union

from .._host._project_files import in_project, make_folder, replace_file

_SCRATCH_PNG: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "figrecipe_scratch_png", default=False
)

#: PIL keyword arguments for a fast, lossless scratch PNG.
SCRATCH_PNG_KWARGS = {"compress_level": 1, "optimize": False}


@contextmanager
def scratch_png_encoding() -> Iterator[None]:
    """Write PNGs in this block with fast, lossless compression.

    For figrecipe-internal temporary images only, never a file the user keeps.
    """
    token = _SCRATCH_PNG.set(True)
    try:
        yield
    finally:
        _SCRATCH_PNG.reset(token)


def is_scratch_png_encoding() -> bool:
    """True inside :func:`scratch_png_encoding`."""
    return _SCRATCH_PNG.get()


def write_image(img, path: Union[str, Path], format=None, **save_kwargs) -> Path:
    """Encode ``img`` in memory and write it to ``path`` with mode ``"wb"``."""
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        from ._optional import missing_extra

        raise missing_extra(exc) from exc

    path = Path(path)
    if format is None:
        format = Image.registered_extensions().get(path.suffix.lower())
        if format is None:
            raise ValueError(
                f"Cannot determine the output image format for '{path}'. "
                "Use a filename ending in an image extension such as .png or .jpg."
            )
    if _SCRATCH_PNG.get() and str(format).upper() == "PNG":
        save_kwargs = {**save_kwargs, **SCRATCH_PNG_KWARGS}
    buf = BytesIO()
    img.save(buf, format=format, **save_kwargs)
    make_folder(path.parent)
    if in_project():
        return replace_file(path, buf.getvalue())
    with open(path, "wb") as fh:
        fh.write(buf.getvalue())
    return path


__all__ = [
    "SCRATCH_PNG_KWARGS",
    "is_scratch_png_encoding",
    "scratch_png_encoding",
    "write_image",
]

# EOF
