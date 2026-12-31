#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Views for the figrecipe editor Django app."""

import json
from pathlib import Path

from .._host._hosting import HostRefusal
from .._host._project_files import project_files
from .._host._turn import HostBusy, HostTookTooLong, drawing
from .._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc


try:
    from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc
try:
    from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

from scitex_sdk.host import CapabilityUnavailable

from . import api_policy
from ._error_hygiene import sanitize_error_response
from ._own_page import is_own_request
from ._project_access import (
    AccessError,
    bind_editor,
    client_path,
    editor_key,
    hub_mode,
    prepare_request,
)
from .handlers import (
    HANDLERS,
    handle_download_fig,
    handle_single_call,
)
from .handlers._files_tree import resolve_working_dir
from .services import get_or_create_editor, remove_editor

logger = slogging.getLogger(__name__)

_STATIC_DIR = Path(__file__).resolve().parent / "static" / "figrecipe"


def _welcome_page(message: str) -> str:
    """Return a simple welcome/error page when no recipe is loaded."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>FigRecipe Editor</title>
<style>
body {{ font-family: -apple-system, sans-serif; background: #1e1e2e;
  color: #e0e0e0; display: flex; align-items: center; justify-content: center;
  height: 100vh; margin: 0; }}
.welcome {{ text-align: center; max-width: 500px; }}
h1 {{ color: #7c5cbf; margin-bottom: 16px; }}
p {{ color: #a0a0b0; line-height: 1.6; }}
code {{ background: #313145; padding: 2px 8px; border-radius: 4px; }}
</style></head>
<body><div class="welcome">
<h1>FigRecipe Editor</h1>
<p>{message}</p>
<p>Example: <code>?recipe=examples/01_line.yaml</code></p>
</div></body></html>"""


def _get_recipe_path(request):
    """Extract recipe_path from request query or body."""
    if request.method == "GET":
        return request.GET.get("recipe", "")
    try:
        data = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        data = {}
    if not isinstance(data, dict):
        return ""
    return data.get("recipe_path", "") or request.GET.get("recipe", "")


def _get_editor(request):
    """Return cached editor for the recipe, or None if no recipe."""
    recipe_path = _get_recipe_path(request)
    if not recipe_path:
        return None
    session_key = editor_key(request, recipe_path)
    try:
        editor = get_or_create_editor(session_key, recipe_path)
        bind_editor(request, editor)
        return editor
    except FileNotFoundError:
        logger.warning("[FigRecipe] Recipe not found: %s", recipe_path)
        return None


def _forget_editor(request):
    """Let the next request open the recipe again."""
    recipe_path = _get_recipe_path(request)
    if recipe_path:
        remove_editor(editor_key(request, recipe_path))


# ── Endpoints that work without an editor ──────────────────────────
_NO_EDITOR_ENDPOINTS = api_policy.NO_EDITOR_ENDPOINTS


def _favicon_data_uri(hex_color: str) -> str:
    """Build a `data:` URI for a plain rounded-square favicon in `hex_color`.

    No image asset needed — generated inline so per-brand favicons (see
    FIGRECIPE_FAVICON_COLOR below) don't require shipping a new static file
    per consumer package.
    """
    from urllib.parse import quote

    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
        f"<rect width='100' height='100' rx='20' fill='{hex_color}'/></svg>"
    )
    return f"data:image/svg+xml,{quote(svg)}"


def _access_response(exc):
    if isinstance(exc, CapabilityUnavailable):
        return JsonResponse({"error": "Project capability is unavailable"}, status=503)
    return JsonResponse({"error": str(exc)}, status=getattr(exc, "status", 400))


@ensure_csrf_cookie
def editor_page(request, view_path=""):
    """Serve the React SPA inside the scitex-ui workspace shell."""
    import os

    try:
        prepare_request(request)
    except (AccessError, CapabilityUnavailable) as exc:
        return _access_response(exc)

    if not hub_mode() and "recipe" not in request.GET:
        initial_recipe = os.environ.get("FIGRECIPE_INITIAL_RECIPE")
        if initial_recipe:
            query = request.GET.copy()
            query["recipe"] = initial_recipe
            return HttpResponseRedirect(f"?{query.urlencode()}")

    from scitex_sdk import ui

    try:
        from django.template.loader import render_to_string
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        raise missing_extra(exc) from exc

    # Try scitex-ui shell template first (standalone with workspace frame)
    try:
        access = getattr(request, "_figrecipe_project", None)
        if access:
            working_dir = client_path(
                request, request._figrecipe_working_dir, project_relative=True
            )
        elif not hub_mode() and request.GET.get("working_dir"):
            working_dir = str(resolve_working_dir(request, None))
        else:
            working_dir = os.environ.get("FIGRECIPE_WORKING_DIR", "")
        working_dir_name = Path(working_dir).name if working_dir else "Files"
        from figrecipe import __version__ as app_version

        # Consumer packages that alias this same CLI/Django app under their
        # own console-script (e.g. scitex-plt) can rebrand the page title
        # and favicon by setting these two env vars before launching the
        # editor (see figrecipe._cli._main's program-name detection) rather
        # than forking the template.
        favicon_color = os.environ.get("FIGRECIPE_FAVICON_COLOR", "")
        from scitex_sdk.ui import branding

        from .handlers.chat import chat_history_available
        from .workspace import has_scoped_zoom

        shell_options = {}
        if not hub_mode() and os.environ.get("FIGRECIPE_AI") == "0":
            shell_options["panes"] = {"ai": "unused"}
        shell = branding.shell_context("figrecipe", **shell_options)

        html = render_to_string(
            "figrecipe/standalone.html",
            {
                "app_name": "figrecipe",
                "chat_history_available": chat_history_available(),
                "has_scoped_zoom": has_scoped_zoom(),
                "app_label": os.environ.get("FIGRECIPE_APP_LABEL", "SciTeX FigRecipe"),
                "app_version": app_version,
                "working_dir": working_dir,
                "working_dir_name": access.name if access else working_dir_name,
                "hosted": access is not None,
                **ui.mount_context(request, view_path=view_path),
                "favicon_href": (
                    _favicon_data_uri(favicon_color) if favicon_color else ""
                ),
                # Apply these shell settings after the mount context.
                **({"shell_theme_default": "system"} if not hub_mode() else {}),
                "shell_lang": shell["shell_lang"],
                **({"panes": shell["panes"]} if "panes" in shell else {}),
            },
            request=request,
        )
        return HttpResponse(html)
    except Exception:
        if hub_mode():
            logger.exception("[FigRecipe] Hosted editor shell is unavailable")
            return JsonResponse({"error": "Editor shell is unavailable"}, status=503)
        # Fallback: serve raw React SPA (no shell)
        react_html = _STATIC_DIR / "index.html"
        if react_html.exists():
            return HttpResponse(react_html.read_text())
        return HttpResponse(
            _welcome_page("React build not found. Run: cd frontend && npm run build")
        )


@ensure_csrf_cookie
def workspace_page(request):
    """Serve the same embedded editor content at any declared leaf mount."""
    try:
        from django.shortcuts import render
    except ImportError as exc:
        raise missing_extra(exc) from exc
    from scitex_sdk import ui

    from .workspace import build_workspace_context

    try:
        context = build_workspace_context(request)
    except (AccessError, CapabilityUnavailable) as exc:
        return _access_response(exc)
    mount = ui.mount_context(request, view_path="workspace/")
    context.update(mount, stx_mount=mount["stx_mount_prefix"])
    return render(request, "figrecipe/workspace.html", context)


def api_dispatch(request, endpoint):
    """Keep CSRF protection at the leaf boundary when mounted in a host.

    Every response leaves through the error-hygiene boundary, so no error
    text reaching the browser carries an absolute server path.
    """
    if hub_mode():
        response = _hosted_api_dispatch(request, endpoint)
    elif is_own_request(request, endpoint):
        response = _dispatch(request, endpoint)
    else:
        text = "The local editor takes changes from its own page only."
        response = JsonResponse({"error": text}, status=403)
    response.setdefault("X-Content-Type-Options", "nosniff")
    return sanitize_error_response(request, response)


@csrf_protect
def _hosted_api_dispatch(request, endpoint):
    try:
        prepare_request(request, endpoint)
        project = request._figrecipe_project.root
        with project_files(project, request._figrecipe_working_dir):
            return _dispatch(request, endpoint)
    except (AccessError, CapabilityUnavailable, HostRefusal) as exc:
        return _access_response(exc)


def _dispatch(request, endpoint):
    """Answer an API call; one that draws takes its turn first."""
    if not api_policy.draws(endpoint):
        return _answer(request, endpoint)
    try:
        with drawing():
            return _answer(request, endpoint)
    except HostBusy as exc:
        return _access_response(exc)
    except HostTookTooLong as exc:
        # The figure was left in the middle of a change: open it afresh.
        _forget_editor(request)
        return _access_response(exc)


def _answer(request, endpoint):
    """Dispatch API calls to handler functions."""
    editor = _get_editor(request)

    # Some endpoints require an editor
    _no_editor = api_policy.allows_no_editor(endpoint)
    if editor is None and not _no_editor:
        handler = HANDLERS.get(endpoint)
        if handler:
            return JsonResponse(
                {"error": "No recipe loaded. Select a file to begin."},
                status=400,
            )

    handler = HANDLERS.get(endpoint)
    if handler:
        try:
            return handler(request, editor)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] API error on /%s", endpoint)
            return JsonResponse({"error": str(e)}, status=500)

    # Parameterized endpoints
    if endpoint.startswith("api/gallery/thumbnail/"):
        from .handlers import handle_gallery_thumbnail

        name = endpoint[len("api/gallery/thumbnail/") :]
        try:
            return handle_gallery_thumbnail(request, editor, name)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] gallery thumbnail/%s", name)
            return JsonResponse({"error": str(e)}, status=500)

    if endpoint.startswith("call/"):
        if editor is None:
            return JsonResponse({"error": "No recipe loaded"}, status=400)
        call_id = endpoint[5:]
        try:
            return handle_single_call(request, editor, call_id)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] API error on /call/%s", call_id)
            return JsonResponse({"error": str(e)}, status=500)

    if endpoint.startswith("download/"):
        if editor is None:
            return JsonResponse({"error": "No recipe loaded"}, status=400)
        fmt = endpoint[9:]
        try:
            return handle_download_fig(request, editor, fmt)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] API error on /download/%s", fmt)
            return JsonResponse({"error": str(e)}, status=500)

    if endpoint.startswith("api/compose/export/"):
        from .handlers.compose import handle_compose_export

        fmt = endpoint[len("api/compose/export/") :]
        try:
            return handle_compose_export(request, editor, fmt)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] compose export/%s", fmt)
            return JsonResponse({"error": str(e)}, status=500)

    if endpoint.startswith("api/file-content/"):
        from .handlers.files import handle_api_file_content

        file_path = endpoint[len("api/file-content/") :]
        try:
            return handle_api_file_content(request, editor, file_path)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] file-content/%s", file_path)
            return JsonResponse({"error": str(e)}, status=500)

    # Chat session parameterized endpoints:
    #   api/chat/sessions/<id>/           -> detail (GET/PATCH/DELETE)
    #   api/chat/sessions/<id>/messages/  -> messages (GET/POST)
    if endpoint.startswith("api/chat/sessions/"):
        from .handlers import handle_api_session_detail, handle_api_session_messages

        rest = endpoint[len("api/chat/sessions/") :]
        # e.g. rest = "42/messages/" or "42/"
        parts = rest.strip("/").split("/")
        try:
            session_id = int(parts[0])
        except (ValueError, IndexError):
            return JsonResponse({"error": "Invalid session ID"}, status=400)

        try:
            if len(parts) >= 2 and parts[1] == "messages":
                return handle_api_session_messages(request, editor, session_id)
            return handle_api_session_detail(request, editor, session_id)
        except (AccessError, HostRefusal) as exc:
            return _access_response(exc)
        except Exception as e:
            logger.exception("[FigRecipe] session/%s", rest)
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": f"Unknown endpoint: {endpoint}"}, status=404)
