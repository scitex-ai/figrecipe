#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Layout solver for converting source lists to mm-based positioning."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from .._host._pictures import open_picture
from .._utils._bundle import find_companion_recipe
from ._source_parser import VECTOR_EXTENSIONS, is_image_file


def _placed_size_mm(image: Path):
    """The size of a picture's panel when notes stand below it, from its recipe."""
    import yaml

    recipe = find_companion_recipe(image)
    if recipe is None:
        return None
    try:
        figure = (yaml.safe_load(recipe.read_text(encoding="utf-8")) or {})["figure"]
        if "panel_bbox" not in figure:
            return None
        width, height = figure["content_size_mm"]
        return float(width), float(height)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        return None


def _recorded_size_mm(recipe: Path):
    """The size a recipe's figure was saved with; None for a recipe without one."""
    from .._serializer import load_recipe

    size = getattr(load_recipe(recipe), "content_size_mm", None)
    return (float(size[0]), float(size[1])) if size else None


def solve_layout_to_mm(
    sources: List[str],
    layout: str = "horizontal",
    gap_mm: float = 5.0,
    cols: Optional[int] = None,
    recorded_sizes: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """Convert list of sources to mm-based positioning dict.

    Parameters
    ----------
    sources : list
        List of source file paths.
    layout : str
        Layout mode: 'horizontal', 'vertical', or 'grid'.
    gap_mm : float
        Gap between panels in mm.
    cols : int, optional
        Columns of a 'grid'. By default as many as make it about square.
    recorded_sizes : bool
        Place a recipe at the size it was saved with. Otherwise it gets
        60 x 45 mm, as ever; this becomes the rule in 0.59.0.

    Returns
    -------
    dict
        Sources dict with mm positioning: {path: {"xy_mm": ..., "size_mm": ...}}
        When a path repeats, keys identify placements and each spec carries its source.
    """
    # Get sizes of all sources
    sizes = []
    for src in sources:
        path = Path(src)
        if not is_image_file(path):
            recorded = _recorded_size_mm(path) if recorded_sizes else None
            sizes.append(recorded or (60.0, 45.0))
            continue

        is_vector = path.suffix.lower() in VECTOR_EXTENSIONS
        if is_vector and (recipe := find_companion_recipe(path)) is not None:
            # The editable recipe can supply the size without rendering the SVG.
            recorded = _recorded_size_mm(recipe) if recorded_sizes else None
            sizes.append(recorded or (60.0, 45.0))
            continue

        with open_picture(path) as img:
            # SVG is drawn at 96 dpi. Keep the 300 dpi convention for rasters.
            dpi = 96 if is_vector else 300
            size_mm = (img.width / dpi * 25.4, img.height / dpi * 25.4)
            sizes.append(_placed_size_mm(path) or size_mm)

    # Calculate positions based on layout
    placements = []
    x, y = 0.0, 0.0

    if layout == "horizontal":
        for w, h in sizes:
            placements.append({"xy_mm": (x, 0.0), "size_mm": (w, h)})
            x += w + gap_mm
    elif layout == "vertical":
        for w, h in sizes:
            placements.append({"xy_mm": (0.0, y), "size_mm": (w, h)})
            y += h + gap_mm
    else:  # grid
        import math

        ncols = cols or max(1, int(math.ceil(math.sqrt(len(sources)))))
        col, row_height = 0, 0.0
        for w, h in sizes:
            placements.append({"xy_mm": (x, y), "size_mm": (w, h)})
            row_height = max(row_height, h)
            col += 1
            x += w + gap_mm
            if col >= ncols:
                col, x = 0, 0.0
                y += row_height + gap_mm
                row_height = 0.0

    if len(set(sources)) == len(sources):
        return dict(zip(sources, placements))
    return {
        f"panel_{index}": {**placement, "source": source}
        for index, (source, placement) in enumerate(zip(sources, placements), start=1)
    }


__all__ = ["solve_layout_to_mm"]
