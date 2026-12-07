#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project-local copies of pack icons, so provenance bundles can carry them.

Icon packs are cached per user (``~/.scitex/figrecipe/icon-packs``), outside
any project. A Clew bundle can only carry files under the project root, and a
read outside it is an external input. Copying each used icon next to the
figure (once; later saves reuse the copy without touching the cache) makes
the icon an ordinary in-project input of the figure.
"""

import shutil
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

from ._icon_packs import pack_of, resolve_named_icon

if TYPE_CHECKING:
    from ._core import Diagram


def localize_icons(
    diagram: "Diagram", folder: Path, relative_to: Optional[Path] = None
) -> List[Path]:
    """Copy each pack icon into ``folder/<pack>/<icon>.<ext>``; draw it from there.

    ``relative_to`` (default: ``folder``'s parent) is the base of the path
    recorded as ``IconSpec.local_file`` / ``icon_assets[].file``.
    """
    base = Path(relative_to) if relative_to is not None else Path(folder).parent
    local_paths: List[Path] = []
    overrides = getattr(diagram, "_icon_local", None)
    if overrides is None:
        overrides = diagram._icon_local = {}
    for iid, icon in diagram._icons.items():
        pack = pack_of(icon.source)
        if pack is None:
            continue
        name = str(icon.source).split(":", 1)[1]
        cached = resolve_named_icon(icon.source)  # stat only, no read
        dst = Path(folder) / pack / f"{name}{cached.suffix.lower()}"
        if not dst.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cached, dst)
        overrides[iid] = dst.resolve()
        try:
            icon.local_file = dst.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            icon.local_file = dst.resolve().as_posix()
        local_paths.append(dst)
    return local_paths


def local_icon_path(diagram: "Diagram", iid: str) -> Optional[Path]:
    """The project-local copy to draw icon ``iid`` from, if it was localized."""
    path = getattr(diagram, "_icon_local", {}).get(iid)
    return path if path is not None and path.is_file() else None


__all__ = ["local_icon_path", "localize_icons"]

# EOF
