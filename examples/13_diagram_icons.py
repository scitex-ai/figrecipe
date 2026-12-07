#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Font Awesome Free icons in a diagram, drawn as vectors.

Fetches the pinned Font Awesome Free release once (SHA-256 verified, cached
under ~/.scitex/figrecipe/icon-packs/fontawesome@6.7.2), then builds a small
architecture diagram with icons and saves it as PDF. The icon credit required
by CC BY 4.0 is written next to the figure for the caption.

Outputs:
    ./13_diagram_icons_out/architecture.pdf
    ./13_diagram_icons_out/architecture.yaml   (recipe incl. icon_assets: pack, version, icon, sha256, licence)
    ./13_diagram_icons_out/icon_credits.txt
"""

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import scitex as stx

import figrecipe as fr
from figrecipe.diagram import Diagram, use_fontawesome


@stx.session
def main(
    CONFIG=stx.session.INJECTED,
    logger=stx.session.INJECTED,
):
    """Build an icon diagram and save it with its icon credit."""
    OUT = Path(CONFIG.SDIR_OUT)
    fr.load_style("SCITEX")
    fa = use_fontawesome()  # offline after the first, verified download

    d = Diagram(width_mm=120, height_mm=50)
    d.add_box("pc", "Researcher's machine", x_mm=27, y_mm=25, width_mm=44, height_mm=22)
    d.add_box("hpc", "HPC cluster", x_mm=95, y_mm=25, width_mm=36, height_mm=22)
    d.add_arrow("pc", "hpc", label="ssh", label_offset_mm=(0.0, 4.0))
    d.add_icon("laptop", f"{fa}:solid/laptop", 27, 42, width_mm=7, height_mm=7)
    d.add_icon("server", f"{fa}:solid/server", 95, 42, width_mm=7, height_mm=7)

    pdf = d.save(OUT / "architecture.pdf", save_debug=False)
    stx.io.save(d.icon_credits(), OUT / "icon_credits.txt")
    logger.info(f"Saved {pdf}; credit: {d.icon_credits()}")
    return 0


if __name__ == "__main__":
    main()
