#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# stx-allow-file: STX-S001 (reason: the standalone core-package demo uses synthetic inputs and no session dependency)
"""Multi-panel figure composition with fr.compose().

Demonstrates two layout modes:
1. Tiled: layout=[["A", "B", "C"]], with named recipe sources
2. Free-form mm-based: sources={path: {"xy_mm": ..., "size_mm": ...}}

Outputs:
    ./03_composition_out/composed_tiled.png
    ./03_composition_out/composed_freeform.png
    ./03_composition_out/composed_freeform.pdf
"""

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import figrecipe as fr

MANUSCRIPT_CANVAS_MM = (85, 42)


def create_sample_panels(output_dir: Path):
    """Record three synthetic panels with comparable axes for the example."""
    series = (
        ("a", "plot", "Line", [1, 4, 2, 5, 3]),
        ("b", "scatter", "Scatter", [2, 3, 1, 4, 2]),
        ("c", "bar", "Bars", [3, 1, 4, 2, 2]),
    )
    paths = []
    for name, kind, title, values in series:
        fig, ax = fr.subplots(axes_width_mm=32, axes_height_mm=28)
        getattr(ax, kind)([1, 2, 3, 4, 5], values, id=name)
        ax.set_xyt("Sample", "Response", title)
        ax.set_xlim(0.5, 5.5)
        ax.set_ylim(0, 6)
        path = output_dir / f"panel_{name}.yaml"
        fr.save(fig, path, verbose=False)
        paths.append(path)
    return paths


def main():
    """Write a tiled PNG and an exact-width two-panel PDF with recipes."""
    output_dir = Path("03_composition_out")
    output_dir.mkdir(parents=True, exist_ok=True)
    panel_a, panel_b, panel_c = create_sample_panels(output_dir)

    tiled, _ = fr.compose(
        sources={"A": panel_a, "B": panel_b, "C": panel_c},
        layout=[["A", "B", "C"]],
        gap_mm=6,
        panel_labels=True,
    )
    fr.save(tiled, output_dir / "composed_tiled.png")

    # Keep room for the panel letters, tick labels and axis titles.
    manuscript, _ = fr.compose(
        canvas_size_mm=MANUSCRIPT_CANVAS_MM,
        sources={
            panel_a: {"xy_mm": (11, 12), "size_mm": (30, 27)},
            panel_b: {"xy_mm": (51, 12), "size_mm": (30, 27)},
        },
        panel_labels=True,
    )
    fr.save(manuscript, output_dir / "composed_freeform.pdf")
    fr.save(manuscript, output_dir / "composed_freeform.png", save_recipe=False)


if __name__ == "__main__":
    main()

# EOF
