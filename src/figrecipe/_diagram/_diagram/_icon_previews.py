#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PNG previews of SVG icon folders, for browsing in file managers.

SVG thumbnails are not shown by many file browsers. These PNGs are for
looking, not for figures: diagrams always draw the SVG as vector paths.
"""

import warnings
from pathlib import Path
from typing import Optional, Union


def render_icon_previews(
    src_dir: Union[str, Path],
    out_dir: Optional[Union[str, Path]] = None,
    *,
    size_px: int = 128,
    color: str = "#333333",
    overwrite: bool = False,
) -> int:
    """Write ``<name>.png`` for every ``<name>.svg`` under ``src_dir``.

    Parameters
    ----------
    src_dir : path
        Folder of SVG icons (searched recursively).
    out_dir : path, optional
        Where to mirror the PNGs; defaults to next to each SVG. Use it for a
        read-only folder.
    size_px : int
        Edge length of the square preview.
    color : str
        Colour for icons that use ``currentColor`` or no explicit fill.
    overwrite : bool
        Re-render previews that already exist.

    Returns
    -------
    int
        Number of previews written. SVGs the vector renderer cannot draw are
        skipped and reported in a single warning.
    """
    import matplotlib

    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt

    from ._svg_vector import UnsupportedSVGError, draw_svg_vector

    src = Path(src_dir)
    dst = Path(out_dir) if out_dir is not None else src
    dpi = 100
    fig = plt.figure(figsize=(size_px / dpi, size_px / dpi), dpi=dpi)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    written, skipped = 0, []
    try:
        for svg in sorted(src.rglob("*.svg")):
            png = (dst / svg.relative_to(src)).with_suffix(".png")
            if png.exists() and not overwrite:
                continue
            ax.clear()
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis("off")
            try:
                draw_svg_vector(ax, svg.read_bytes(), 0.5, 0.5, 0.9, 0.9, color, 1.0)
            except UnsupportedSVGError as exc:
                skipped.append(f"{svg.name} ({exc})")
                continue
            png.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(png, dpi=dpi, transparent=True)
            written += 1
    finally:
        plt.close(fig)
    if skipped:
        warnings.warn(
            f"{len(skipped)} icon preview(s) skipped (not vector-renderable): "
            + ", ".join(skipped[:5])
            + (" ..." if len(skipped) > 5 else ""),
            UserWarning,
            stacklevel=2,
        )
    return written


__all__ = ["render_icon_previews"]

# EOF
