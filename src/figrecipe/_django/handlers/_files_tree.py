#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Directory-listing helpers for the file handlers.

Tree enrichment (recipe-file filtering + has_image/is_current flags), recipe
detection, and working-dir/backend resolution — the self-contained unit shared
by ``handle_api_tree`` / ``handle_api_files``. Extracted from ``files.py`` to
keep that handler module focused and under the line limit.
"""

from pathlib import Path

from ..._host._project_files import open_named


def _enrich_tree(tree, working_dir, editor, files_backend):
    """Add figrecipe-specific metadata to a generic file tree.

    Filters to recipe files only (must contain figure: and axes:),
    and adds has_image and is_current flags.
    """
    enriched = []
    for item in tree:
        if item["type"] == "directory":
            children = _enrich_tree(
                item.get("children", []), working_dir, editor, files_backend
            )
            if children:
                enriched.append({**item, "children": children})
        else:
            # Skip non-recipe files and overrides
            name = item["name"]
            if name.endswith(".overrides.yaml") or name == "__pycache__":
                continue
            rel_path = item["path"]
            full_path = working_dir / rel_path
            # Use relative path for backend reads, absolute for fallback
            if not _is_figrecipe_yaml_rel(rel_path, files_backend):
                continue
            png_path = Path(rel_path).with_suffix(".png").as_posix()
            enriched.append(
                {
                    **item,
                    "has_image": files_backend.exists(png_path),
                    "is_current": bool(
                        editor
                        and getattr(editor, "recipe_path", None)
                        and full_path.resolve() == editor.recipe_path.resolve()
                    ),
                }
            )
    return enriched


def _drop_link_aliases(tree, working_dir):
    """List each recipe once, even when a symlink also names it.

    A pipeline may save a figure in a run's output folder and link a stable
    name to it (``figures/x.yaml`` -> ``../run_out/figures/x.yaml``). Both
    paths are the same recipe, so the listing keeps only the shortest path
    (fewest folders, then alphabetical) -- the stable name a manuscript cites.
    """
    files = []

    def collect(items):
        for item in items:
            if item["type"] == "directory":
                collect(item.get("children", []))
            else:
                files.append(item["path"])

    collect(tree)

    def real(rel_path):
        try:
            return (Path(working_dir) / rel_path).resolve()
        except OSError:
            return rel_path

    keep = {}
    for rel_path in files:
        key = real(rel_path)
        best = keep.get(key)
        rank = (len(Path(rel_path).parts), rel_path)
        if best is None or rank < (len(Path(best).parts), best):
            keep[key] = rel_path
    kept = set(keep.values())

    def prune(items):
        out = []
        for item in items:
            if item["type"] == "directory":
                children = prune(item.get("children", []))
                if children:
                    out.append({**item, "children": children})
            elif item["path"] in kept:
                out.append(item)
        return out

    return prune(tree)


def _find_default_working_dir():
    """Find the working directory — respects FIGRECIPE_WORKING_DIR env var."""
    import os

    env_dir = os.environ.get("FIGRECIPE_WORKING_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir():
            return p
    return Path.cwd()


# A file the backend refuses to read is simply "not a recipe" -- never a
# server error. scitex-app's FileSystemBackend raises ValueError("Path
# traversal detected") when a listed path resolves outside the root (e.g. a
# symlinked node_modules/@scitex/ui -> ../../scitex-ui in the figrecipe source
# tree). Without ValueError here, that single unreadable entry propagated out
# of the per-file recipe check and 500'd the whole /api/files tree.
_UNREADABLE = (OSError, UnicodeDecodeError, FileNotFoundError, ValueError)


# How much of a recipe the key check scans. A saved recipe carries its whole
# style block under `figure:` before the top-level `axes:` key, so the first
# `axes:` of a real recipe sits ~5 KB in. The former 2 KB window found it only
# by accident (inside `pie_show_axes:`), so any recipe saved without that
# style key vanished from the file list. The file is read whole either way;
# the bound only caps the substring search on a pathological file.
_RECIPE_SCAN_CHARS = 1_000_000


def _looks_like_recipe(text: str) -> bool:
    """True when the text carries both recipe keys, `figure:` and `axes:`."""
    head = text[:_RECIPE_SCAN_CHARS]
    return "figure:" in head and "axes:" in head


def _is_figrecipe_yaml(path: Path, files_backend=None) -> bool:
    """Check if a YAML file is a figrecipe recipe (has figure: and axes: keys)."""
    try:
        if files_backend is not None:
            text = files_backend.read(str(path))
        else:
            with open_named(path, "r", errors="ignore") as stream:
                text = stream.read()
        return _looks_like_recipe(text)
    except _UNREADABLE:
        return False


def _is_figrecipe_yaml_rel(rel_path: str, files_backend) -> bool:
    """Check if a YAML file is a figrecipe recipe using a relative path."""
    try:
        return _looks_like_recipe(files_backend.read(rel_path))
    except _UNREADABLE:
        return False


def workspace_has_a_recipe(working_dir, max_depth: int = 3, *, access=None) -> bool:
    """True when ``working_dir`` already holds at least one figrecipe recipe.

    Bounded on purpose (depth and file count): this runs on the first paint
    of the editor to decide whether the workspace is genuinely empty, and a
    user's project directory can be arbitrarily large. It short-circuits on
    the first recipe found, so the common case costs one directory read.
    """
    import os

    root = Path(working_dir)
    if not root.is_dir():
        return False
    root_depth = len(root.parts)
    inspected = 0
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        if len(here.parts) - root_depth >= max_depth:
            dirnames[:] = []
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if not name.endswith((".yaml", ".yml")) or name.endswith(".overrides.yaml"):
                continue
            inspected += 1
            if inspected > 200:
                return False
            candidate = here / name
            if access is not None:
                from scitex_sdk.host import AccessError

                try:
                    candidate = access.path(candidate)
                except (AccessError, OSError, ValueError):
                    continue
            if _is_figrecipe_yaml(candidate):
                return True
    return False


def _local_build_tree(files_backend, extensions=None):
    """Fallback tree builder when scitex-app is not installed."""
    tree = []
    for f in files_backend.list("", extensions=extensions or []):
        tree.append({"name": Path(f).name, "path": f, "type": "file"})
    return tree


def resolve_working_dir(request, editor):
    """Resolve the workspace directory for a request — ONE implementation.

    Precedence: the live editor's own ``working_dir``, then the caller's
    ``?working_dir=`` (which a multi-tenant host OVERWRITES server-side per
    user before the request reaches this package), then
    ``FIGRECIPE_WORKING_DIR``, then the process cwd.

    Every handler that reads or writes the user's workspace must come
    through here. ``handle_gallery_add`` used to keep its own private
    version — ``editor.working_dir or Path.cwd()`` — which consulted
    NEITHER the query param NOR the env var. In any deployment where the
    server's cwd is not the workspace (the hosted editor runs from the
    Django project root; ``figrecipe-editor --dir X`` runs from wherever it
    was launched) the two disagreed, so clicking a gallery template wrote
    the recipe into the SERVER's directory while ``api/switch`` looked for
    it in the USER's. See the module docstring in ``handlers/gallery.py``.
    """
    scoped = getattr(request, "_figrecipe_working_dir", None)
    if scoped is not None:
        return scoped
    working_dir = getattr(editor, "working_dir", None) if editor else None
    wd_param = request.GET.get("working_dir")
    if wd_param:
        wd_path = Path(wd_param)
        if wd_path.is_dir():
            working_dir = wd_path
    if working_dir is None:
        working_dir = _find_default_working_dir()
    return Path(working_dir)


def _get_working_dir_and_backend(request, editor):
    """Resolve working directory and files backend from request context."""
    working_dir = resolve_working_dir(request, editor)

    access = getattr(request, "_figrecipe_project", None)
    if access is not None:
        from .._project_access import ProjectFiles

        return working_dir, ProjectFiles(access, working_dir)

    files_backend = editor.files if editor else None
    if files_backend is None:
        try:
            from scitex_sdk.app import get_files

            files_backend = get_files(root=str(working_dir), backend="local")
        except ImportError:
            from .._local_files import LocalFilesAdapter

            files_backend = LocalFilesAdapter(working_dir)

    return working_dir, files_backend
