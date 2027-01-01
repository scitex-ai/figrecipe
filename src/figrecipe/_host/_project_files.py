#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Files a figure reads and writes, kept inside the project it belongs to.

A recipe names files: its data tables, icon images, an overrides file. On a
researcher's own machine those names mean what they say. A host works on many
projects from one process, so there every file is opened relative to one
declared project folder (:func:`project_files`), one folder at a time and
never through a link that leads out of it. The check and the opening are the
same step, so a folder that changes in between makes no difference.

Writing never goes through a link: a file is written beside its final name and
then takes its place, and a link that was there is replaced, not followed.
"""

import os
import secrets
import shutil
import stat
import sys
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator, NamedTuple, Optional, Tuple, Union

from ._hosting import HostRefusal, is_hosted
from ._limits import check_bytes

PathLike = Union[str, Path]


class _Bounds(NamedTuple):
    root: Path  # nothing outside this folder
    base: Path  # where relative names start
    scratch: Tuple[Path, ...] = ()  # figrecipe's own temporary folders

    def home(self, path: Path) -> Optional[Path]:
        """The one of these folders that holds ``path``."""
        for folder in (self.root, *self.scratch):
            if path.is_relative_to(folder):
                return folder
        return None


_BOUNDS: ContextVar[Optional[_Bounds]] = ContextVar(
    "figrecipe_project_files", default=None
)

_NO_FOLLOW = getattr(os, "O_NOFOLLOW", 0)
_FOLDER = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | _NO_FOLLOW
_BY_FOLDER = os.open in os.supports_dir_fd and os.rename in os.supports_dir_fd


@contextmanager
def project_files(root: PathLike, base: Optional[PathLike] = None) -> Iterator[None]:
    """Keep every file figrecipe opens in this block inside ``root``.

    ``base`` (default: ``root``) is the folder relative names start from. A
    host wraps each piece of work on a project in this.
    """
    root = Path(root).resolve()
    bounds = _Bounds(root, Path(base).resolve() if base is not None else root)
    token = _BOUNDS.set(bounds)
    try:
        yield
    finally:
        _BOUNDS.reset(token)


@contextmanager
def recipe_files(recipe: PathLike) -> Iterator[Path]:
    """Bind an unscoped hosted recipe and yield its path in that scope."""
    path = Path(recipe)
    if _BOUNDS.get() is not None or not is_hosted():
        yield path
        return
    path = path.absolute()
    with project_files(path.resolve().parent):
        yield path


@contextmanager
def output_files(path: PathLike) -> Iterator[PathLike]:
    """In a host that declared no project, a save reaches its own folder only.

    For a program of the host that saves a figure itself, at a place it chose.
    A request of figrecipe's own pages always declares its project. Yields the
    path to write to: the real folder, because nothing is written through a link.
    """
    if _BOUNDS.get() is not None or not is_hosted() or hasattr(path, "write"):
        yield path
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    folder = path.parent.resolve()
    with project_files(folder):
        yield folder / path.name


@contextmanager
def scratch_folder(prefix: str = "figrecipe-") -> Iterator[Path]:
    """A temporary folder that figrecipe may also use inside a project."""
    with tempfile.TemporaryDirectory(prefix=prefix) as name:
        folder = Path(name).resolve()
        bounds = _BOUNDS.get()
        if bounds is None:
            yield folder
            return
        token = _BOUNDS.set(bounds._replace(scratch=(*bounds.scratch, folder)))
        try:
            yield folder
        finally:
            _BOUNDS.reset(token)


def _bounds() -> Optional[_Bounds]:
    bounds = _BOUNDS.get()
    if bounds is None and is_hosted():
        raise HostRefusal(
            "This figure uses a file, and the host has not said which project "
            "folder it belongs to (figrecipe._host._project_files.project_files)."
        )
    return bounds


def _outside(path: PathLike) -> HostRefusal:
    return HostRefusal(
        f"This figure uses the file '{Path(path).name}', which is not inside "
        "the project. Copy it into the project and use that copy."
    )


def in_project() -> bool:
    """True inside :func:`project_files`."""
    return _BOUNDS.get() is not None


def locate(path: PathLike) -> Path:
    """The real file ``path`` names; refused when it is outside the project."""
    bounds = _bounds()
    if bounds is None:
        return Path(path)
    try:
        real = (bounds.base / path).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise _outside(path) from exc
    if bounds.home(real) is None:
        raise _outside(path)
    return real


def named_path(path: PathLike) -> Path:
    """``path`` as it was named, once :func:`locate` has accepted it."""
    bounds = _bounds()
    locate(path)
    return Path(path) if bounds is None else bounds.base / path


def _step(name: str, folder: int, create: bool) -> int:
    try:
        return os.open(name, _FOLDER, dir_fd=folder)
    except FileNotFoundError:
        if not create:
            raise
    try:
        os.mkdir(name, dir_fd=folder)
    except FileExistsError:
        pass
    return os.open(name, _FOLDER, dir_fd=folder)


@contextmanager
def _open_folder(
    folder: Path, bounds: _Bounds, create: bool = False, named: PathLike = ""
) -> Iterator[int]:
    """A descriptor of ``folder``, reached from the root without any link."""
    if not _BY_FOLDER:
        raise HostRefusal("This operating system cannot host figrecipe projects.")
    folder = Path(os.path.abspath(bounds.base / folder))
    home = bounds.home(folder)
    if home is None:
        raise _outside(named or folder)
    here = os.open(home, _FOLDER)
    try:
        for name in folder.relative_to(home).parts:
            try:
                deeper = _step(name, here, create)
            except (PermissionError, FileNotFoundError):
                raise
            except OSError as exc:  # a link where a folder should be
                raise _outside(named or folder) from exc
            # In this order a stop in between leaves a descriptor open; the
            # other order would close one that may be somebody else's by then.
            here, passed = deeper, here
            os.close(passed)
        yield here
    finally:
        os.close(here)


def open_named(path: PathLike, mode: str = "rb", **kwargs):
    """``open`` for reading a file a figure names (a regular file, in bounds)."""
    bounds = _bounds()
    if bounds is None:
        return open(path, mode, **kwargs)
    real = locate(path)
    with _open_folder(real.parent, bounds, named=path) as folder:
        flags = os.O_RDONLY | _NO_FOLLOW | getattr(os, "O_NONBLOCK", 0)
        try:
            handle = os.open(real.name, flags, dir_fd=folder)
        except FileNotFoundError:
            raise FileNotFoundError(f"File not found: {real}") from None
        except OSError as exc:
            raise _outside(path) from exc
    try:
        found = os.fstat(handle)
        if not stat.S_ISREG(found.st_mode):
            raise _outside(path)
        check_bytes(found.st_size, path)
    except HostRefusal:
        os.close(handle)
        raise
    return os.fdopen(handle, mode, **kwargs)


def make_folder(path: PathLike) -> None:
    """Create ``path`` and its parents."""
    bounds = _bounds()
    if bounds is None:
        Path(path).mkdir(parents=True, exist_ok=True)
        return
    with _open_folder(Path(path), bounds, create=True):
        pass


def replace_file(path: PathLike, content: bytes) -> Path:
    """Write ``content`` as ``path`` in one step, replacing whatever has the name.

    A reader sees the old file or the new one, never a part. A link with this
    name is replaced by the file; its target is left alone. The permissions of
    a file that is replaced are kept.
    """
    path = Path(path)
    bounds = _bounds()
    if bounds is None and not _BY_FOLDER:
        partial = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
        try:
            partial.write_bytes(content)
            os.replace(partial, path)
        finally:
            partial.unlink(missing_ok=True)
        return path
    if bounds is None:
        folder = os.open(path.parent, os.O_RDONLY)
        try:
            _replace_in(folder, path.name, content)
        finally:
            os.close(folder)
    else:
        with _open_folder(path.parent, bounds, create=True, named=path) as folder:
            _replace_in(folder, path.name, content)
    return path


def _replace_in(folder: int, name: str, content: bytes) -> None:
    partial = f".{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NO_FOLLOW
    handle = os.open(partial, flags, 0o666, dir_fd=folder)
    try:
        with os.fdopen(handle, "wb") as stream:
            try:
                old = os.stat(name, dir_fd=folder, follow_symlinks=False)
                if stat.S_ISREG(old.st_mode):
                    os.fchmod(stream.fileno(), stat.S_IMODE(old.st_mode))
            except FileNotFoundError:
                pass
            stream.write(content)
        os.replace(partial, name, src_dir_fd=folder, dst_dir_fd=folder)
    except BaseException:
        os.unlink(partial, dir_fd=folder)
        raise


def write_beside(path: PathLike, content: bytes) -> Path:
    """Write a data or caption file that belongs to a recipe.

    An ordinary local file is rewritten in place, as before. A link is replaced
    by the file: in a composed figure it leads to another figure's data. Inside
    a declared project the write is always :func:`replace_file`.
    """
    path = Path(path)
    if _bounds() is not None or path.is_symlink():
        return replace_file(path, content)
    path.write_bytes(content)
    return path


def copy_result(scratch: PathLike, path: PathLike) -> None:
    """Copy a finished scratch file to the place the caller chose."""
    if _bounds() is not None:
        replace_file(path, Path(scratch).read_bytes())
    else:
        shutil.copyfile(scratch, path)


def link_beside(path: PathLike, target: str) -> None:
    """Make ``path`` a link to ``target``, replacing what has the name."""
    path = Path(path)
    bounds = _bounds()
    if bounds is None:
        if path.is_symlink() or path.exists():
            path.unlink()
        path.symlink_to(target)
        return
    with _open_folder(path.parent, bounds, named=path) as folder:
        try:
            os.unlink(path.name, dir_fd=folder)
        except FileNotFoundError:
            pass
        os.symlink(target, path.name, dir_fd=folder)


def remove_file(path: PathLike) -> None:
    """Remove a file, or a link without touching what it leads to."""
    path = Path(path)
    bounds = _bounds()
    if bounds is None:
        path.unlink()
        return
    with _open_folder(path.parent, bounds, named=path) as folder:
        os.unlink(path.name, dir_fd=folder)


def remove_tree(path: PathLike) -> None:
    """Remove a folder with everything in it."""
    path = Path(path)
    bounds = _bounds()
    if bounds is None:
        shutil.rmtree(path)
        return
    if sys.version_info < (3, 11):
        raise OSError("removing a project folder needs Python 3.11")
    with _open_folder(path.parent, bounds, named=path) as folder:
        shutil.rmtree(path.name, dir_fd=folder)


def move_file(old: PathLike, new: PathLike) -> None:
    """Give a file (or a link) a new name; an existing name is kept."""
    old, new = Path(old), Path(new)
    bounds = _bounds()
    if bounds is None:
        if new.is_symlink() or new.exists():
            raise FileExistsError(f"File already exists: {new.name}")
        old.rename(new)
        return
    with _open_folder(old.parent, bounds) as source:
        with _open_folder(new.parent, bounds) as target:
            try:
                os.stat(new.name, dir_fd=target, follow_symlinks=False)
            except FileNotFoundError:
                os.rename(old.name, new.name, src_dir_fd=source, dst_dir_fd=target)
                return
    raise FileExistsError(f"File already exists: {new.name}")


def refuse_links(*paths: PathLike) -> None:
    """Refuse a name that is a link; a missing file is fine."""
    for path in map(Path, paths):
        if path.is_symlink():
            raise HostRefusal(
                f"'{path.name}' beside this figure is a link, and the editor "
                "does not write through links. Replace it with a file."
            )


__all__ = [
    "copy_result",
    "in_project",
    "link_beside",
    "locate",
    "make_folder",
    "move_file",
    "named_path",
    "open_named",
    "project_files",
    "recipe_files",
    "refuse_links",
    "remove_file",
    "remove_tree",
    "replace_file",
    "scratch_folder",
    "write_beside",
]

# EOF
