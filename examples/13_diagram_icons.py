#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Save a vector diagram with Font Awesome Free icons and caption credit."""

import argparse
from pathlib import Path


def main():
    """Render the example using a verified local copy of the icon pack."""
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument(
        "--archive",
        type=Path,
        help="Use and verify a local release ZIP if the pack is absent.",
    )
    sources.add_argument(
        "--download",
        action="store_true",
        help="Allow a download if the pack is absent.",
    )
    parser.add_argument("--cache-dir", type=Path, help="Use this icon cache directory.")
    args = parser.parse_args()

    import matplotlib

    import figrecipe as fr
    from figrecipe.diagram import Diagram, use_fontawesome

    matplotlib.use("Agg")
    try:
        pack = use_fontawesome(
            archive=args.archive,
            download=args.download,
            cache_dir=args.cache_dir,
            previews=False,
        )
    except (OSError, ValueError) as error:
        parser.error(
            f"{error}. Provide a verified release with --archive or allow --download."
        )

    fr.load_style("SCITEX")
    diagram = Diagram(width_mm=120, height_mm=50)
    diagram.add_box(
        "pc",
        "Workstation",
        x_mm=29,
        y_mm=25,
        width_mm=43,
        height_mm=19,
        icon=f"{pack}:solid/laptop",
        icon_position="left",
    )
    diagram.add_box(
        "hpc",
        "HPC cluster",
        x_mm=92,
        y_mm=25,
        width_mm=41,
        height_mm=19,
        icon=f"{pack}:solid/server",
        icon_position="left",
    )
    diagram.add_arrow("pc", "hpc", label="SSH", label_offset_mm=(0, 4))

    output = Path("13_diagram_icons_out")
    output.mkdir(exist_ok=True)
    path = output / "architecture.pdf"
    saved = diagram.save(path, save_debug=False)
    if saved.name != path.name:
        parser.exit(1, f"Diagram validation failed. See {saved}.\n")
    credits = output / "icon_credits.txt"
    credits.write_text(diagram.icon_credits() + "\n", encoding="utf-8")
    print(f"Saved {saved}, its YAML recipe, and {credits}.")


if __name__ == "__main__":
    main()
