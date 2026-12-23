#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""``api/new``: create a blank figure recipe in the project's figure folder."""

import time

from ..._host._hosting import HostRefusal
from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

try:
    from django.http import JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

from .._figure_dir import figure_dir_rel
from .._project_access import client_path
from ._files_tree import _get_working_dir_and_backend
from .core import _dpi_from_request

logger = slogging.getLogger(__name__)


def handle_api_new(request, editor):
    """Create a new blank figure file.

    Works with no recipe loaded (``editor is None``): the create endpoint itself
    must not require an editor, since a first-run user has none yet. In that
    case we resolve the workspace the same way every other no-editor handler
    does (``_get_working_dir_and_backend``) and bootstrap an ``EditorState`` for
    it, so the new figure lands in the user's working directory — not the
    server's cwd — and the browser can immediately edit it.
    """
    from figrecipe import reproduce, save, subplots
    from figrecipe._editor._helpers import render_with_overrides

    try:
        fig, ax = subplots()
        ax.set_title("New Figure")

        working_dir, files = _get_working_dir_and_backend(request, editor)

        previous_dark = bool(getattr(editor, "dark_mode", False))

        folder = figure_dir_rel(working_dir)
        prefix = f"{folder}/" if folder else ""
        counter = 1
        while True:
            rel_path = f"{prefix}new_figure_{counter:03d}.yaml"
            if not files.exists(rel_path):
                break
            counter += 1
        file_path = working_dir / rel_path

        from ..._host._project_files import refuse_links
        from .._project_access import check_output

        for output in (
            file_path,
            file_path.with_suffix(".png"),
            file_path.with_suffix(".tex"),
            file_path.with_suffix(".overrides.json"),
            file_path.with_name(f"{file_path.stem}_data"),
        ):
            check_output(request, output)
            refuse_links(output)

        save(fig, file_path.with_suffix(".png"), validate=False, verbose=False)
        reproduced_fig, _ = reproduce(file_path)

        # A newly created recipe must not replace the previous recipe's
        # cached record, imports, or overrides.
        from .._project_access import bind_editor, editor_key
        from ..services import EditorState, _editor_cache

        editor = EditorState(
            fig=reproduced_fig,
            recipe_path=file_path,
            working_dir=working_dir,
            dark_mode=previous_dark,
        )
        bind_editor(request, editor)
        _editor_cache[editor_key(request, file_path)] = (editor, time.time())
        editor.fig = reproduced_fig
        editor.recipe_path = file_path
        editor.working_dir = working_dir
        editor._hitmap_generated = False
        editor._color_map = {}
        editor._overrides = None  # reset overrides; lazy rebuild from style

        img, bboxes, size = render_with_overrides(
            editor.fig,
            editor.get_effective_style(),
            editor.dark_mode,
            dpi=_dpi_from_request(request),
        )
        editor._hitmap_generated = False
        editor._color_map = {}

        return JsonResponse(
            {
                "success": True,
                "image": img,
                "bboxes": bboxes,
                "color_map": {},
                "img_size": {"width": size[0], "height": size[1]},
                "file": str(file_path.relative_to(working_dir)),
                "file_name": file_path.stem,
                "working_dir": client_path(request, working_dir, project_relative=True),
            }
        )
    except Exception as e:
        from scitex_sdk.host import AccessError

        if isinstance(e, (AccessError, HostRefusal)):
            raise
        logger.exception("[FigRecipe] api_new failed")
        return JsonResponse({"error": str(e)}, status=500)


__all__ = ["handle_api_new"]
