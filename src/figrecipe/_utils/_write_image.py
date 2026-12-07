#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write a PIL image to a file without opening the file for reading.

``PIL.Image.save(path)`` opens ``path`` with mode ``"w+b"`` (read-write).
Inside a Clew session, a read-write open of an existing file is recorded as
a read, hashed before the new bytes land: re-saving a figure made it an
input of the run that rewrote it. Encoding into memory and writing with
``"wb"`` keeps the file a pure output.
"""

from io import BytesIO
from pathlib import Path
from typing import Union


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
    buf = BytesIO()
    img.save(buf, format=format, **save_kwargs)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(buf.getvalue())
    return path


__all__ = ["write_image"]

# EOF
