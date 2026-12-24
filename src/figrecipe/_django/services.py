#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Editor service -- creation, caching.

Editors are cached in-process because route handlers mutate
the matplotlib figure directly (labels, legend, axes positions).
Uses a lightweight EditorState dataclass.
"""

import hashlib
import io
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .._host._turn import drawing
from .._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

logger = slogging.getLogger(__name__)

# In-process cache: session_key -> (editor, last_access_time)
_editor_cache: Dict[str, Tuple[Any, float]] = {}
_CACHE_TTL_SECONDS = 3600  # 1 hour


@dataclass
class EditorState:
    """Lightweight editor state (replaces Flask FigureEditor)."""

    fig: Any = None
    recipe_path: Optional[Path] = None
    style: Optional[Dict[str, Any]] = None
    working_dir: Path = field(default_factory=Path.cwd)
    dark_mode: bool = False
    _color_map: Optional[Dict] = None
    _style_name: str = "SCITEX"
    _hitmap_generated: bool = False
    imported_table: Optional[Dict[str, Any]] = None
    # The recipe file as this editor last read or wrote it (see changed_by_others).
    _recipe_digest: Optional[str] = None

    # StyleOverrides for layered style management
    _overrides: Any = None

    # FilesBackend for file I/O abstraction (lazy-initialized)
    _files_backend: Any = None

    @property
    def files(self):
        """Get FilesBackend for file operations.

        The local backend of scitex-sdk, or LocalFilesAdapter (pure pathlib)
        without the SDK. The backend is named: with ``SCITEX_API_TOKEN`` set the
        SDK would take the folder for the name of an app in the cloud.
        """
        if self._files_backend is None:
            try:
                from scitex_sdk.app import get_files

                self._files_backend = get_files(
                    root=str(self.working_dir), backend="local"
                )
            except ImportError:
                from ._local_files import LocalFilesAdapter

                self._files_backend = LocalFilesAdapter(self.working_dir)
        return self._files_backend

    @property
    def overrides(self):
        """Access the style overrides object."""
        if self._overrides is None:
            from figrecipe._editor._overrides import StyleOverrides

            self._overrides = StyleOverrides(self.style or {})
        return self._overrides

    @property
    def style_overrides(self):
        """Alias for overrides (used by style handlers)."""
        return self.overrides

    def get_effective_style(self) -> Dict[str, Any]:
        """Get the effective style with overrides."""
        return self.overrides.get_effective_style(dark_mode=self.dark_mode)


def recipe_digest(recipe_path: Optional[Path]) -> Optional[str]:
    """The recipe file as it is now, with its data; ``None`` without such a file.

    The numbers may stand in files beside the recipe (``chart_data/``,
    ``chart.csv``). These are told apart by size and time, not read: they can be
    large, and this is asked with every request.
    """
    try:
        recipe = Path(recipe_path)
        found = hashlib.sha256(recipe.read_bytes())
        beside = recipe.with_name(f"{recipe.stem}_data")
        for path in (recipe.with_suffix(".csv"), *sorted(beside.glob("*"))):
            if path.is_file():
                about = path.stat()
                found.update(f"{path.name} {about.st_size} {about.st_mtime_ns}\n".encode())
        return found.hexdigest()
    except (OSError, TypeError):
        return None


def changed_by_others(editor: EditorState) -> bool:
    """Whether the recipe was written since this editor last read or saved it.

    Another session, an app or the AI may have drawn the figure anew. An editor
    that went on with its own copy would put the old figure back with its next
    change.
    """
    known = getattr(editor, "_recipe_digest", None)
    now = recipe_digest(editor.recipe_path) if known else None
    return now is not None and now != known


def get_or_create_editor(
    session_key: str,
    recipe_path: str,
    style: Optional[str] = None,
) -> EditorState:
    """Get cached editor or create a new one."""
    _cleanup_expired()

    if session_key in _editor_cache:
        editor, _ = _editor_cache[session_key]
        # Older mutation-based switch/new handlers could leave a cache key
        # pointing at another recipe. A read must never reuse that record.
        cached_path = getattr(editor, "recipe_path", None)
        same = cached_path and Path(cached_path).resolve() == Path(recipe_path).resolve()
        if same and not changed_by_others(editor):
            _editor_cache[session_key] = (editor, time.time())
            return editor
        _editor_cache.pop(session_key, None)

    with drawing():
        editor = _create_editor(recipe_path, style)
    _editor_cache[session_key] = (editor, time.time())
    return editor


def remove_editor(session_key: str) -> None:
    """Remove an editor from cache."""
    _editor_cache.pop(session_key, None)


def _create_editor(
    recipe_path: str,
    style: Optional[str] = None,
) -> EditorState:
    """Create an EditorState from recipe path."""
    from figrecipe._editor import _resolve_source, _resolve_style
    from figrecipe._editor._hitmap import generate_hitmap, hitmap_to_base64

    # Taken before the recipe is read: what is written while it is read and drawn
    # must count as a change. A picture is opened by the recipe beside it.
    before = {}
    if recipe_path:  # a new figure has no file yet
        source = Path(recipe_path)
        for path in (source, source.with_suffix(".yaml")):
            before[path.resolve()] = recipe_digest(path)
    fig, resolved_path = _resolve_source(recipe_path)
    logger.debug("[FigRecipe] Read %s", recipe_path)
    # A figure from a file keeps the look its recipe gives it. The style loaded in
    # this process may be left from other code in it; it is for new ones.
    style_dict = None if recipe_path and style is None else _resolve_style(style)

    mpl_fig = fig._fig if hasattr(fig, "_fig") else fig
    saved_facecolors = []
    for ax in mpl_fig.get_axes():
        saved_facecolors.append((ax, ax.get_facecolor()))
        ax.set_facecolor("none")
    # Settles the layout; the image itself is not used.
    mpl_fig.savefig(io.BytesIO(), format="png", dpi=150, transparent=True)
    for ax, fc in saved_facecolors:
        ax.set_facecolor(fc)

    hitmap_img, color_map = generate_hitmap(fig)
    hitmap_base64 = hitmap_to_base64(hitmap_img)

    editor = EditorState(
        fig=fig,
        # A linked recipe is edited where it really is.
        recipe_path=resolved_path.resolve() if resolved_path else None,
        style=style_dict,
        working_dir=Path(recipe_path).parent if recipe_path else Path.cwd(),
        _color_map=color_map,
        _hitmap_generated=True,
    )
    editor._hitmap_base64 = hitmap_base64
    editor._recipe_digest = before.get(editor.recipe_path)
    logger.info("[FigRecipe] Created editor for %s", recipe_path)
    return editor


def _cleanup_expired() -> None:
    """Remove expired editors from cache."""
    now = time.time()
    expired = [
        k for k, (_, ts) in _editor_cache.items() if now - ts > _CACHE_TTL_SECONDS
    ]
    for k in expired:
        _editor_cache.pop(k, None)
