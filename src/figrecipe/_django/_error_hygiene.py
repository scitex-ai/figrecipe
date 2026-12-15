"""Keep server paths out of the error text the editor sends to the browser.

Handlers report failures as ``{"error": str(exc)}``, and exception text often
names a file by its absolute server path (``/app/data/users/<user>/proj/...``).
That leaks the host's layout to the browser. Rather than reword every message,
the API boundary rewrites every absolute path in an error response: a path
inside the project becomes project-relative (``figures/x_data/a.csv``), any
other becomes ``[server path]``. The full text stays in the server log.
"""

import json
import os
import re
from pathlib import Path

from .._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

logger = slogging.getLogger(__name__)

REDACTED = "[server path]"

# A POSIX absolute path: a "/" that does not continue a word, URL, or
# relative path ("https://x", "figures/a", "1/2" are left alone), followed by
# path characters up to whitespace, a quote or a bracket.
_ABS_PATH = re.compile(r"(?<![\w.~:/\\-])/[^\s'\"`<>|,;()\[\]{}]+")
_TRAILING = ".:!?"


def redact_paths(text, roots):
    """Return ``text`` with each absolute path made relative to ``roots``.

    A path under one of ``roots`` (tried in order) becomes relative to it;
    every other absolute path becomes ``[server path]``.
    """
    bases = []
    for root in roots:
        for base in (Path(root), _resolved(root)):
            if base is not None and base not in bases:
                bases.append(base)

    def replace(match):
        raw = match.group(0)
        path = raw.rstrip(_TRAILING)
        tail = raw[len(path) :]
        normal = Path(os.path.normpath(path))
        for base in bases:
            try:
                return normal.relative_to(base).as_posix() + tail
            except ValueError:
                continue
        return REDACTED + tail

    return _ABS_PATH.sub(replace, text)


def _resolved(root):
    try:
        return Path(root).resolve()
    except OSError:
        return None


def _scrub(value, roots):
    if isinstance(value, str):
        return redact_paths(value, roots)
    if isinstance(value, dict):
        return {key: _scrub(item, roots) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrub(item, roots) for item in value]
    return value


def _project_roots(request):
    """The folders a browser-visible path may be expressed relative to."""
    access = getattr(request, "_figrecipe_project", None)
    if access is not None:
        return [access.root]
    from .handlers._files_tree import _find_default_working_dir

    roots = []
    working_dir = request.GET.get("working_dir") if hasattr(request, "GET") else None
    if working_dir and Path(working_dir).is_absolute():
        roots.append(Path(working_dir))
    roots.append(_find_default_working_dir())
    return roots


def sanitize_error_response(request, response):
    """Rewrite server paths in an error response; other responses pass through.

    An error response is any 4xx/5xx JSON body, or a successful JSON body that
    carries an ``error`` field (e.g. a listing that partly failed).
    """
    if "json" not in response.get("Content-Type", "") or getattr(
        response, "streaming", False
    ):
        return response
    failed = response.status_code >= 400
    if not failed and b'"error"' not in response.content:
        return response
    try:
        payload = json.loads(response.content)
    except ValueError:
        return response
    roots = _project_roots(request)
    if failed:
        clean = _scrub(payload, roots)
    elif isinstance(payload, dict) and "error" in payload:
        clean = {**payload, "error": _scrub(payload["error"], roots)}
    else:
        return response
    if clean != payload:
        logger.warning(
            "[FigRecipe] server paths removed from a %s response: %s",
            response.status_code,
            payload.get("error", payload) if isinstance(payload, dict) else payload,
        )
        response.content = json.dumps(clean).encode()
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))
    return response
