#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZIP bundles, opened and written like every other project file."""

import io
import zipfile
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, Union

from ._hosting import HostRefusal, is_hosted
from ._project_files import open_named, recipe_files, replace_file

#: What a bundle may hold when a host unpacks it.
MAX_UNPACKED_BYTES = 200_000_000
MAX_MEMBERS = 10_000


@contextmanager
def read_zip(path: Union[str, Path]) -> Iterator[zipfile.ZipFile]:
    """Open a bundle for reading."""
    with open_named(path) as stream, zipfile.ZipFile(stream) as bundle:
        members = bundle.infolist()
        size = sum(member.file_size for member in members)
        if is_hosted() and (size > MAX_UNPACKED_BYTES or len(members) > MAX_MEMBERS):
            raise HostRefusal(
                f"The bundle '{Path(path).name}' is too large to open here. "
                "Unpack it into the project and open the recipe inside."
            )
        yield bundle


@contextmanager
def write_zip(path: Union[str, Path]) -> Iterator[zipfile.ZipFile]:
    """Write a bundle; it takes its name when it is complete."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
        yield bundle
    replace_file(path, buffer.getvalue())


def read_members(path: Union[str, Path]) -> Dict[str, bytes]:
    """Every member of a bundle by name."""
    with read_zip(path) as bundle:
        return {name: bundle.read(name) for name in bundle.namelist()}


def write_members(path: Union[str, Path], members: Dict[str, bytes]) -> None:
    """Replace a bundle by one with these members."""
    with write_zip(path) as bundle:
        for name, content in members.items():
            bundle.writestr(name, content)


def is_zip(path: Union[str, Path]) -> bool:
    """True for an existing ZIP file."""
    try:
        with recipe_files(path), open_named(path) as stream:
            return zipfile.is_zipfile(stream)
    except OSError:
        return False


__all__ = ["is_zip", "read_members", "read_zip", "write_members", "write_zip"]

# EOF
