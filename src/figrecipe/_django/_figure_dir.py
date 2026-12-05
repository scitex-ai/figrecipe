#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Where figures the editor creates land inside a project.

A project that keeps its figures in a top-level ``figures/`` folder (the
SciTeX project templates do, and ``scitex-writer`` discovers project figures
anywhere outside hidden and writer directories) gets new recipes, gallery
copies and composed canvases there. A working directory without that folder
-- a standalone editor on an arbitrary directory -- keeps using its root; the
editor never creates the folder on its own.
"""

from pathlib import Path

FIGURES_DIRNAME = "figures"


def figure_dir_rel(working_dir) -> str:
    """Folder for new figures, relative to ``working_dir`` (``""`` = root)."""
    return FIGURES_DIRNAME if (Path(working_dir) / FIGURES_DIRNAME).is_dir() else ""


def figure_dir(working_dir) -> Path:
    """Absolute folder for new figures inside ``working_dir``."""
    return Path(working_dir) / figure_dir_rel(working_dir)


__all__ = ["FIGURES_DIRNAME", "figure_dir", "figure_dir_rel"]
