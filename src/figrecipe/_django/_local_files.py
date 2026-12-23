#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local filesystem adapter matching scitex-app's FilesBackend protocol.

Used as fallback when scitex-app is not installed or when running standalone.
Zero external dependencies — pure pathlib.
"""

from pathlib import Path
from typing import List, Optional, Union

from .._host._project_files import make_folder, open_named, refuse_links, replace_file


class LocalFilesAdapter:
    """FilesBackend-compatible adapter wrapping pathlib for local filesystem."""

    def __init__(self, root: Union[str, Path]):
        self._root = Path(root).resolve()

    def read(self, path: str, *, binary: bool = False) -> Union[str, bytes]:
        resolved = self._resolve(path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {path}")
        if binary:
            with open_named(resolved) as stream:
                return stream.read()
        with open_named(resolved, "r", errors="ignore") as stream:
            return stream.read()

    def write(self, path: str, content: Union[str, bytes]) -> None:
        if not isinstance(content, bytes):
            content = content.encode("utf-8")
        self._store(self._entry(path), content)

    def list(
        self,
        directory: str = "",
        *,
        extensions: Optional[List[str]] = None,
    ) -> List[str]:
        target = self._resolve(directory) if directory else self._root
        if not target.is_dir():
            return []
        results = []
        for entry in sorted(target.iterdir(), key=lambda x: x.name.lower()):
            if entry.name.startswith("."):
                continue
            rel = str(entry.relative_to(self._root))
            if extensions:
                if entry.is_file() and entry.suffix.lower() in extensions:
                    results.append(rel)
                elif entry.is_dir():
                    results.append(rel)
            else:
                results.append(rel)
        return results

    def exists(self, path: str) -> bool:
        return self._resolve(path).exists()

    def delete(self, path: str) -> None:
        entry = self._entry(path)
        if not (entry.is_symlink() or entry.exists()):
            raise FileNotFoundError(f"File not found: {path}")
        entry.unlink()

    def rename(self, old_path: str, new_path: str) -> None:
        old = self._entry(old_path)
        new = self._entry(new_path)
        if not (old.is_symlink() or old.exists()):
            raise FileNotFoundError(f"File not found: {old_path}")
        if new.is_symlink() or new.exists():
            raise FileExistsError(f"File already exists: {new_path}")
        old.rename(new)

    def copy(self, src_path: str, dest_path: str) -> None:
        self._store(self._entry(dest_path), self.read(src_path, binary=True))

    @staticmethod
    def _store(entry: Path, content: bytes) -> None:
        refuse_links(entry)
        make_folder(entry.parent)
        replace_file(entry, content)

    def _entry(self, path: str) -> Path:
        """The name itself inside its real folder: a link, not where it leads."""
        folder, _, name = path.rstrip("/").rpartition("/")
        if name in ("", ".", ".."):
            raise ValueError(f"Not a file name: {path!r}")
        return self._resolve(folder or ".") / name

    def _resolve(self, path: str) -> Path:
        resolved = (self._root / path.lstrip("/")).resolve()
        if not resolved.is_relative_to(self._root):
            raise ValueError(f"Path traversal detected: {path!r}")
        return resolved
