#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Save legends flagged with ``loc='separate'`` to a standalone file.

Background
----------
``ax.legend(loc='separate')`` is the figrecipe-extended legend mode that
lifts the legend out of the main panel and writes it as its OWN image so a
busy plot can stay readable. The :mod:`figrecipe._wrappers._legend_wrapper`
side records the request onto ``fig._separate_legend_params``; this module
is the save-time consumer that actually writes the file.

Filename convention
-------------------
For a figure saved as ``<base>.<ext>`` the legend file is::

    <base>_legend.<ext>

so that ``fr.save(fig, "fig01_traces.png")`` produces ``fig01_traces.png``
(the data panel) AND ``fig01_traces_legend.png`` (the lifted legend) — same
stem, ``_legend`` suffix, same extension. The companion recipe is
``fig01_traces_legend.yaml``.

Previously the separate-legend save was delegated to a
``scitex.io._save_modules._legends`` helper, and the resulting filename did
not always follow the figure-base convention (the operator reported it as
"おかしい"). Owning the wiring in figrecipe pins the naming policy to a
single source of truth.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
from matplotlib import rcdefaults

from .._host._project_files import write_beside
from .._host._turn import drawing
from ..styles._rcparams import apply_recorded_rcparams

__all__ = ["legend_paths_for_figure", "save_separate_legends", "separate_legend_paths"]


def legend_paths_for_figure(image_path: Path) -> Tuple[Path, Path]:
    """Return ``(<base>_legend.<ext>, <base>_legend.yaml)`` for *image_path*.

    Parameters
    ----------
    image_path : Path
        The figure image path. The legend's image extension matches.

    Returns
    -------
    (image_legend_path, recipe_legend_path)
    """
    image_path = Path(image_path)
    stem = image_path.stem
    suffix = image_path.suffix or ".png"
    img = image_path.with_name(f"{stem}_legend{suffix}")
    yml = image_path.with_name(f"{stem}_legend.yaml")
    return img, yml


def _legend_recipe(params: Dict[str, Any], image_filename: str) -> Dict[str, Any]:
    """Build a YAML-serializable recipe dict for a single separate legend."""
    return {
        "figrecipe": "1.0",
        "kind": "separate_legend",
        "image": image_filename,
        "axis_id": params.get("axis_id"),
        "figsize": list(params.get("figsize", (4, 2))),
        "frameon": bool(params.get("frameon", True)),
        "fancybox": bool(params.get("fancybox", False)),
        "shadow": bool(params.get("shadow", False)),
        "labels": list(params.get("labels", [])),
        "kwargs": params.get("kwargs", {}),
    }


def separate_legend_paths(fig, image_path: Path) -> List[Tuple[Path, Path]]:
    """Return the image and recipe paths for each pending standalone legend."""
    mpl_fig = getattr(fig, "_fig", fig)
    params_list = getattr(mpl_fig, "_separate_legend_params", None) or []
    base_img, base_yml = legend_paths_for_figure(image_path)
    return [
        (
            base_img.with_name(f"{base_img.stem}_{i}{base_img.suffix}"),
            base_yml.with_name(f"{base_yml.stem}_{i}.yaml"),
        )
        if i
        else (base_img, base_yml)
        for i in range(len(params_list))
    ]


def _render_legend(params, fmt, dpi, rcparams) -> bytes:
    with drawing():
        if rcparams is not None:
            rcdefaults()
            apply_recorded_rcparams(rcparams)
        legend_fig = plt.figure(figsize=tuple(params.get("figsize", (4, 2))))
        try:
            legend_fig.legend(
                handles=params.get("handles", []),
                labels=params.get("labels", []),
                loc="center",
                frameon=bool(params.get("frameon", True)),
                fancybox=bool(params.get("fancybox", False)),
                shadow=bool(params.get("shadow", False)),
                **(params.get("kwargs") or {}),
            )
            image = io.BytesIO()
            legend_fig.savefig(image, format=fmt, dpi=dpi, bbox_inches="tight")
            return image.getvalue()
        finally:
            plt.close(legend_fig)


def save_separate_legends(
    fig,
    image_path: Path,
    *,
    dpi: int = 300,
    save_recipe: bool = True,
) -> List[Tuple[Path, Optional[Path]]]:
    """Write any legends flagged ``loc='separate'`` to their own files.

    Reads ``fig._separate_legend_params`` (populated by
    :func:`figrecipe._wrappers._legend_wrapper._record_separate_legend`) and
    for each entry creates a standalone figure that contains only the
    legend, then writes it next to *image_path* with the ``_legend``
    suffix. Multiple separate legends on one figure are disambiguated with
    a numeric tail: ``<base>_legend.<ext>``, ``<base>_legend_1.<ext>``, …

    Parameters
    ----------
    fig : matplotlib.figure.Figure or RecordingFigure
        The source figure. ``fig._separate_legend_params`` is consulted.
    image_path : Path
        The main figure's image path. Legend filenames are derived from
        ``image_path.stem`` and ``image_path.suffix``.
    dpi : int
        DPI for the legend image.
    save_recipe : bool
        If True, also write ``<base>_legend.yaml`` describing the legend so
        the bundle round-trips.

    Returns
    -------
    list of (image_path, recipe_path or None)
        One entry per legend written. Empty list when the figure has no
        separate-legend requests.
    """
    mpl_fig = getattr(fig, "_fig", fig)
    params_list = getattr(mpl_fig, "_separate_legend_params", None) or []
    if not params_list:
        return []

    rcparams = getattr(getattr(fig, "record", None), "rcparams", None)
    written: List[Tuple[Path, Optional[Path]]] = []
    for params, (img_path, yml_path) in zip(
        params_list, separate_legend_paths(fig, image_path)
    ):
        write_beside(
            img_path, _render_legend(params, img_path.suffix[1:], dpi, rcparams)
        )

        recipe_path: Optional[Path] = None
        if save_recipe:
            import yaml as _yaml

            recipe_path = yml_path
            recipe = _legend_recipe(params, img_path.name)
            text = _yaml.safe_dump(recipe, sort_keys=False)
            write_beside(recipe_path, text.encode("utf-8"))

        written.append((img_path, recipe_path))

    return written


# EOF
