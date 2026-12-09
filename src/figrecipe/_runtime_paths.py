#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runtime-path resolver for figrecipe.

Convention (scitex ecosystem-wide):
    - Static config:   ~/.scitex/figrecipe/<file>            (e.g. config.yaml)
    - Runtime data:    ~/.scitex/figrecipe/runtime/<sub>/    (cache, jobs, ...)

The SCITEX_DIR env var is resolved by scitex-config so users can relocate
the whole tree.

Public API:
    runtime_dir(sub=None, ensure=True) -> Path
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Optional

from scitex_config import get_scitex_dir

_LEGACY_RUNTIME_DIRS = {"cache", "jobs"}


def runtime_dir(sub: Optional[str] = None, ensure: bool = True) -> Path:
    """Resolve a figrecipe runtime path.

    Parameters
    ----------
    sub : str, optional
        Sub-resource name (e.g. ``"cache"``, ``"jobs"``). Forward slashes are
        respected so nested resources work: ``runtime_dir("cache/png")``.
        If ``None``, returns the top-level runtime directory.
    ensure : bool, optional
        If True (default), create the directory tree if missing.

    Returns
    -------
    pathlib.Path
        Absolute path under ``<SCITEX_DIR>/figrecipe/runtime[/sub]``.
    """
    root = get_scitex_dir() / "figrecipe"
    parts = str(sub).strip("/").split("/") if sub else []
    path = root.joinpath("runtime", *parts)
    if parts and parts[0] in _LEGACY_RUNTIME_DIRS:
        legacy = root / parts[0]
        if legacy.is_dir():
            warnings.warn(
                f"FigRecipe no longer reads the legacy runtime directory "
                f"{legacy}. The current location is {root / 'runtime' / parts[0]}.",
                UserWarning,
                stacklevel=2,
            )
    if ensure:
        path.mkdir(parents=True, exist_ok=True)
    return path


__all__ = ["runtime_dir"]
