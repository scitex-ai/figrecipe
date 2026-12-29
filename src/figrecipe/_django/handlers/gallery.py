#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gallery handler — serve template categories, thumbnails, and the first figure.

WHY A CLICK USED TO DO NOTHING
------------------------------
Clicking a template is TWO requests: ``api/gallery/add`` copies the recipe
into the workspace, then ``api/switch`` opens it. They disagreed about where
the workspace IS.

``handle_gallery_add`` resolved ``editor.working_dir or Path.cwd()``. It never
looked at ``?working_dir=`` (what a multi-tenant host injects per user) and
never looked at ``FIGRECIPE_WORKING_DIR`` (what ``figrecipe-editor --dir X``
sets). ``api/switch`` looked at all four. Whenever the server's cwd is not the
workspace — the hosted editor runs from the Django project root, and the CLI
runs from wherever it was launched — the template was written to the SERVER's
directory and the user's workspace stayed empty. Measured on a stock checkout
with ``FIGRECIPE_WORKING_DIR`` pointed at an empty temp dir:

    AFTER add -> workspace contents : []
    AFTER add -> server cwd contents: ['plot_plot.yaml', 'plot_plot_data']

That failed in one of two ways, neither of which named the cause:
  * the server's directory is not writable (a read-only image layer, a
    root-owned cwd) — ``shutil.copy2`` raises, the dispatcher turns it into a
    500, and the UI shows "Failed to add template"; or
  * it IS writable — the copy lands outside the user's workspace, and
    ``api/switch``'s relative-path fallback then found the server's copy and
    reported success, moving the session's whole ``working_dir`` onto the
    server's directory. The figure appeared; the file was never in the
    project, and on a shared host it was in a directory common to every user.

Both are fixed by routing every workspace read/write through ONE resolver,
:func:`~._files_tree.resolve_working_dir`, and by copying via the single
:func:`copy_template_into` used by both the click and the first-figure seed.
"""

import base64
import json
import os
from importlib.util import find_spec
from pathlib import Path

from .._project_access import client_path

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    from ..._utils._optional import missing_extra

    raise missing_extra(exc) from exc

# The install hint is imported in the FAILURE path, not at module scope, on
# purpose: this module is loaded BY PATH by two packaging tests
# (tests/figrecipe/_django/handlers/test_gallery.py and
# tests/develop/test__gallery_templates_packaged.py use
# spec_from_file_location), and a module-level relative import needs a
# __package__ those loaders do not necessarily give it. With Django present --
# every supported install path, since the [editor] extra supplies it -- the
# relative import below never executes at all, so the module loads in any
# context; without Django the figure cannot be served anyway.
try:
    from django.http import JsonResponse
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    from ..._utils._optional import missing_extra

    raise missing_extra(exc) from exc

logger = slogging.getLogger(__name__)


def gettext_noop(message):
    """Mark a label for extraction; Django's own reads settings at import time."""
    return message


def _files_tree():
    """Import the working-dir resolver lazily.

    ``tests/figrecipe/_django/handlers/test_gallery.py`` loads THIS module by
    file path (``spec_from_file_location``) to exercise asset resolution
    without a configured Django app registry, and a file-path load has no
    parent package for a relative import to bind to — so this is an absolute
    import, deferred to call time. Every caller below runs inside a real
    request, where the app registry is configured.
    """
    from figrecipe._django.handlers import _files_tree as module

    return module


_PKG_ROOT = Path(__file__).resolve().parents[2]  # figrecipe/

# Gallery templates are PACKAGE DATA, resolved inside the package.
#
# This used to read:
#     _EXAMPLES_DIR = _PKG_ROOT.parents[1] / "examples" / "02_plot_and_reproduce_all_out"
# which climbs OUT of the package into a repo-relative path. Two things follow,
# and together they made the gallery empty by construction:
#   1. In an installed wheel that resolves into site-packages, where no
#      `examples/` exists — so the gallery was empty in EVERY deployment, not
#      just occasionally.
#   2. That directory is generated example OUTPUT (note the `_out` suffix). It
#      is not committed, so it was absent from a fresh checkout too.
# `handle_gallery_available` includes a template only if its yaml exists, so all
# 18 were filtered out and the UI showed "No templates available for this
# category" — with no error anywhere, because filtering everything out is not a
# failure, it just looks like having nothing.
#
# The assets now ship inside the package (see gallery_templates/), which is what
# makes them survive `pip install`. Keep them here: a path that leaves the
# package cannot be relied on once the package is installed rather than checked out.
TEMPLATES_DIR = _PKG_ROOT / "_django" / "gallery_templates"

# Backwards-compatible alias: the old module-level name is still referenced by
# out-of-tree code and by operators debugging a deployment.
_EXAMPLES_DIR = TEMPLATES_DIR

# Category → template mapping (template name → display label)
GALLERY_TEMPLATES = {
    "line": [
        {"name": "plot_plot", "label": gettext_noop("Line"), "icon": "fa-chart-line"},
        {
            "name": "plot_fill_between",
            "label": gettext_noop("Fill Between"),
            "icon": "fa-chart-area",
        },
        {
            "name": "plot_stackplot",
            "label": gettext_noop("Stack"),
            "icon": "fa-layer-group",
        },
    ],
    "scatter": [
        {
            "name": "plot_scatter",
            "label": gettext_noop("Scatter"),
            "icon": "fa-braille",
        },
    ],
    "categorical": [
        {"name": "plot_bar", "label": gettext_noop("Bar"), "icon": "fa-chart-bar"},
        {"name": "plot_boxplot", "label": gettext_noop("Box"), "icon": "fa-box"},
        {
            "name": "plot_violinplot",
            "label": gettext_noop("Violin"),
            "icon": "fa-guitar",
        },
    ],
    "distribution": [
        {
            "name": "plot_hist",
            "label": gettext_noop("Histogram"),
            "icon": "fa-chart-column",
        },
        {"name": "plot_hist2d", "label": gettext_noop("Hist 2D"), "icon": "fa-th"},
        {"name": "plot_ecdf", "label": gettext_noop("ECDF"), "icon": "fa-chart-line"},
    ],
    "statistical": [
        {
            "name": "plot_errorbar",
            "label": gettext_noop("Error Bar"),
            "icon": "fa-arrows-alt-v",
        },
    ],
    "grid": [
        {"name": "plot_imshow", "label": gettext_noop("Image"), "icon": "fa-image"},
        {"name": "plot_matshow", "label": gettext_noop("Matrix"), "icon": "fa-th"},
    ],
    "area": [
        {
            "name": "plot_fill_between",
            "label": gettext_noop("Fill Between"),
            "icon": "fa-chart-area",
        },
        {
            "name": "plot_stackplot",
            "label": gettext_noop("Stack Plot"),
            "icon": "fa-layer-group",
        },
    ],
    "contour": [
        {
            "name": "plot_contourf",
            "label": gettext_noop("Contour"),
            "icon": "fa-mountain",
        },
    ],
    "vector": [],
    "special": [
        {"name": "plot_pie", "label": gettext_noop("Pie"), "icon": "fa-chart-pie"},
        {
            "name": "plot_specgram",
            "label": gettext_noop("Spectrogram"),
            "icon": "fa-wave-square",
        },
        {
            "name": "plot_eventplot",
            "label": gettext_noop("Event"),
            "icon": "fa-timeline",
        },
        {
            "name": "plot_graph",
            "label": gettext_noop("Graph"),
            "icon": "fa-project-diagram",
        },
    ],
}


def _get_thumbnail_b64(name: str) -> str:
    """Read pre-rendered PNG thumbnail as base64 string."""
    png_path = _EXAMPLES_DIR / f"{name}.png"
    if png_path.exists():
        return base64.b64encode(png_path.read_bytes()).decode("ascii")
    return ""


def _template_has_dependencies(name: str) -> bool:
    return name != "plot_graph" or find_spec("networkx") is not None


def available_categories():
    """Resolve gallery categories against the on-disk template assets.

    Pure — no Django, no request. Returns ``{category: [item, ...]}`` with
    empty categories dropped, exactly as the API serialises it. Split out of
    :func:`handle_gallery_available` so the asset resolution that broke in
    production is testable without a configured Django app registry.
    """
    if not TEMPLATES_DIR.is_dir():
        # Returning {} here is a 200 with an empty body, which is how this
        # defect stayed silent: nothing in any log said the assets were gone.
        logger.warning(
            "Gallery template assets missing: %s does not exist. The Template "
            "Gallery will render empty. This usually means the package was "
            "built without its gallery_templates package data.",
            TEMPLATES_DIR,
        )
        return {}

    categories = {}
    for cat_key, templates in GALLERY_TEMPLATES.items():
        items = []
        for tmpl in templates:
            yaml_path = TEMPLATES_DIR / f"{tmpl['name']}.yaml"
            if yaml_path.exists() and _template_has_dependencies(tmpl["name"]):
                items.append(
                    {
                        "name": tmpl["name"],
                        "label": tmpl["label"],
                        "icon": tmpl["icon"],
                        "path": str(yaml_path),
                        "has_thumbnail": (
                            TEMPLATES_DIR / f"{tmpl['name']}.png"
                        ).exists(),
                    }
                )
        if items:
            categories[cat_key] = items

    if not categories:
        logger.warning(
            "Gallery resolved ZERO templates from %s (%d declared). The "
            "Template Gallery will render empty.",
            TEMPLATES_DIR,
            sum(len(v) for v in GALLERY_TEMPLATES.values()),
        )

    return categories


def handle_gallery_available(request, editor):
    """Return gallery categories with available templates, labels in the active language."""
    try:
        from django.utils.translation import gettext
    except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
        from ..._utils._optional import missing_extra

        raise missing_extra(exc) from exc

    hosted = getattr(request, "_figrecipe_project", None) is not None
    categories = {
        category: [
            {
                **item,
                "label": gettext(item["label"]),
                "path": Path(item["path"]).name if hosted else item["path"],
            }
            for item in items
        ]
        for category, items in available_categories().items()
    }
    return JsonResponse({"categories": categories})


def handle_gallery_thumbnail(request, editor, name: str):
    """Return base64 PNG thumbnail for a template."""
    b64 = _get_thumbnail_b64(name)
    if not b64:
        return JsonResponse({"error": f"No thumbnail for {name}"}, status=404)
    return JsonResponse({"image": f"data:image/png;base64,{b64}"})


def _template_files(template_name: str, name: str) -> dict:
    """What a copy of the template called ``name`` consists of: path -> bytes.

    A recipe names its data by the folder beside it, so a copy under another
    name names its own folder.
    """
    recipe = (TEMPLATES_DIR / f"{template_name}.yaml").read_bytes()
    data_dir = f"{template_name}_data"
    if name != template_name:
        recipe = recipe.replace(data_dir.encode(), f"{name}_data".encode())
    files = {f"{name}.yaml": recipe}
    source_dir = TEMPLATES_DIR / data_dir
    for source in sorted(source_dir.rglob("*")) if source_dir.is_dir() else ():
        if source.is_file():
            relative = source.relative_to(source_dir).as_posix()
            files[f"{name}_data/{relative}"] = source.read_bytes()
    return files


def _is_untouched(folder: Path, files: dict) -> bool:
    """Whether every file of a copy still holds what the template has."""
    try:
        return all((folder / p).read_bytes() == data for p, data in files.items())
    except OSError:
        return False


def _free_name(template_name: str, folder: Path) -> str:
    """The first of ``name``, ``name_2``, ... that nothing in the folder has."""
    name, number = template_name, 1
    while any(
        os.path.lexists(folder / f"{name}{end}") for end in (".yaml", ".png", "_data")
    ):
        number += 1
        name = f"{template_name}_{number}"
    return name


def copy_template_into(template_name: str, working_dir) -> str:
    """Copy ``<template>.yaml`` + ``<template>_data/`` into ``working_dir``.

    Returns the recipe's filename, relative to ``working_dir`` — which is
    exactly what ``api/switch`` expects as its ``path``. A figure that is there
    already is never written over: an untouched copy is used again, and beside
    a changed one the new copy gets a name of its own (``<template>_2.yaml``).

    Raises ``FileNotFoundError`` when the template does not ship. Copying the
    data directory is NOT optional: a recipe names its data by a path
    relative to its own parent, so a recipe copied without its ``_data/``
    sibling loads and then dies in ``_serializer/_load.py`` — the gallery
    looks healthy and the click produces nothing.
    """
    working_dir = Path(working_dir)
    yaml_src = TEMPLATES_DIR / f"{template_name}.yaml"
    if not yaml_src.exists():
        raise FileNotFoundError(f"Template not found: {template_name}")

    from figrecipe._host._project_files import make_folder, refuse_links, replace_file

    files = _template_files(template_name, template_name)
    if _is_untouched(working_dir, files):
        return yaml_src.name

    name = _free_name(template_name, working_dir)
    refuse_links(working_dir / f"{name}_data")
    # The data first: a recipe that can be seen can be drawn.
    for path, content in reversed(_template_files(template_name, name).items()):
        make_folder((working_dir / path).parent)
        replace_file(working_dir / path, content)
    return f"{name}.yaml"


def handle_gallery_add(request, editor):
    """Copy a gallery template into the USER's workspace and report its path.

    The frontend then calls ``api/switch`` with the returned ``recipe_path``,
    so this handler and that one must agree on where the workspace is — see
    the module docstring for what happened when they did not.
    """
    try:
        data = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        data = {}

    template_name = data.get("template", "")
    if not template_name:
        return JsonResponse({"error": "No template specified"}, status=400)

    if not _template_has_dependencies(template_name):
        return JsonResponse(
            {"error": "Graph templates require the figrecipe[graph] extra."},
            status=422,
        )

    working_dir = _files_tree().resolve_working_dir(request, editor)
    from .._figure_dir import figure_dir_rel

    folder = figure_dir_rel(working_dir)
    try:
        recipe_name = copy_template_into(template_name, working_dir / folder)
        if folder:
            recipe_name = f"{folder}/{recipe_name}"
    except FileNotFoundError:
        return JsonResponse(
            {"error": f"Template not found: {template_name}"}, status=404
        )
    except OSError as exc:
        # Say WHERE it failed. The old code's PermissionError surfaced as a
        # bare 500 with no directory in it, which is unactionable when the
        # directory is the actual defect.
        logger.exception(
            "[FigRecipe] could not copy template %s into %s",
            template_name,
            working_dir,
        )
        return JsonResponse(
            {"error": f"Could not write template into {working_dir}: {exc}"},
            status=500,
        )

    return JsonResponse(
        {
            "recipe_path": recipe_name,
            "working_dir": client_path(request, working_dir, project_relative=True),
            "copied": True,
        }
    )


# The figure a brand-new workspace opens on. It is an ordinary shipped recipe
# (two traces, 48 points, ~1.5 KB of csv), copied in by exactly the same code
# path a gallery click takes — so the first impression cannot break while the
# click still works, and vice versa. It is deliberately NOT one of the
# GALLERY_TEMPLATES entries: it carries real axis labels and a title, so what
# the visitor lands on reads as a figure someone made rather than a sample of
# a plot type.
DEMO_TEMPLATE_NAME = "demo_first_figure"


def handle_gallery_demo(request, editor):
    """Return the recipe an empty workspace should open on, seeding it once.

    The editor used to open on an empty grid over an empty file tree — a tool
    that shows neither what it makes nor a way to get there. This gives a
    brand-new visitor a real figure AND the data table behind it on first
    paint.

    Three outcomes, all HTTP 200 so the caller never has to distinguish an
    error from a decision:
      * ``{"recipe_path": "<name>.yaml", "seeded": true}``  — just written.
      * ``{"recipe_path": "<name>.yaml", "seeded": false}`` — already there
        (a returning visitor gets their figure back, and re-seeding is never
        an overwrite of edits they made).
      * ``{"recipe_path": null, "reason": ...}`` — the workspace already has
        recipes of its own. A real project must not be littered with a demo,
        so the caller falls back to the template gallery.
    """
    # The page URL already names a figure (e.g. "Open in FigRecipe" from Stats);
    # the client appends it to every call. Opening the demo would race it onto the canvas.
    if request.GET.get("recipe"):
        return JsonResponse({"recipe_path": None, "reason": "a recipe was requested"})

    working_dir = _files_tree().resolve_working_dir(request, editor)
    demo_recipe = working_dir / f"{DEMO_TEMPLATE_NAME}.yaml"

    if demo_recipe.exists():
        return JsonResponse({"recipe_path": demo_recipe.name, "seeded": False})

    if _files_tree().workspace_has_a_recipe(
        working_dir, access=getattr(request, "_figrecipe_project", None)
    ):
        return JsonResponse(
            {"recipe_path": None, "reason": "workspace already has recipes"}
        )

    try:
        recipe_name = copy_template_into(DEMO_TEMPLATE_NAME, working_dir)
    except (FileNotFoundError, OSError) as exc:
        # A missing first impression is a disappointment, never an outage:
        # the caller falls back to the gallery grid.
        logger.warning(
            "[FigRecipe] could not seed the demo figure into %s: %s",
            working_dir,
            exc,
        )
        return JsonResponse({"recipe_path": None, "reason": str(exc)})

    return JsonResponse({"recipe_path": recipe_name, "seeded": True})
