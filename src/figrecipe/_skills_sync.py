#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Warn when the installed figrecipe skill is older than this package.

``scitex-dev dev skills install --package figrecipe`` copies this package's
``_skills/figrecipe`` into ``$SCITEX_DIR/skills/figrecipe/public/`` (linked
from ``~/.claude/skills``) and records the source in
``.scitex-skills.json``. A later ``pip install -U figrecipe`` replaces the
package but not the copy, so agents read stale docs.

On import, if that copy was installed from *this* installation and its files
differ from this package's, one short warning names the fix. Nothing is
written: the refresh itself belongs to scitex-dev
(``scitex-dev dev skills sync`` / ``scitex-dev dev skills install --package
figrecipe``).
"""

import json
import os
from pathlib import Path
from typing import Optional

_SKILL = "figrecipe"
SOURCE_DIR = Path(__file__).resolve().parent / "_skills" / _SKILL
FIX_COMMAND = "scitex-dev dev skills install --package figrecipe"
_WARNED = False


def _projection_root() -> Path:
    # Same rule as scitex_config local_state.user_root(); not imported here so
    # a bare ``import figrecipe`` stays light (no logging/config imports).
    user_root = Path(os.environ.get("SCITEX_DIR", str(Path.home() / ".scitex")))
    return user_root / "skills" / _SKILL / "public"


def _recorded_source(marker: Path) -> Optional[Path]:
    try:
        meta = json.loads(marker.read_text())
    except (OSError, ValueError):
        return None
    for skill in meta.get("skills", []):
        if skill.get("name") == _SKILL and skill.get("source"):
            return Path(skill["source"])
    return None


def _same_files(src: Path, dst: Path) -> bool:
    def files(root: Path):
        return {
            p.relative_to(root).as_posix(): p
            for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }

    a, b = files(src), files(dst)
    return a.keys() == b.keys() and all(
        a[k].read_bytes() == b[k].read_bytes() for k in a
    )


def skills_projection_is_stale(root: Optional[Path] = None) -> bool:
    """True when this installation's installed skill copy differs from its source."""
    root = Path(root) if root is not None else _projection_root()
    marker = root / ".scitex-skills.json"
    installed = root / _SKILL
    if not marker.is_file() or not installed.is_dir() or not SOURCE_DIR.is_dir():
        return False
    source = _recorded_source(marker)
    if source is None or source.resolve() != SOURCE_DIR:
        return False  # installed from another environment: not ours to judge
    return not _same_files(SOURCE_DIR, installed)


def warn_if_installed_skill_is_stale(root: Optional[Path] = None) -> bool:
    """Warn (at most once per process) if the installed skill copy is stale."""
    global _WARNED
    if _WARNED or not skills_projection_is_stale(root):
        return False
    _WARNED = True
    import warnings

    warnings.warn(
        f"figrecipe: the installed figrecipe skill is older than this package; "
        f"refresh it with `{FIX_COMMAND}`",
        UserWarning,
        stacklevel=3,
    )
    return True


__all__ = [
    "FIX_COMMAND",
    "skills_projection_is_stale",
    "warn_if_installed_skill_is_stale",
]

# EOF
