#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Save, inspect, and replay a ZIP bundle containing a figure and its data.

Run ``python 01_bundle_format.py`` to write the archive and a loose-file
version to ``01_bundle_format_out/`` in the current directory.
"""

from pathlib import Path
from zipfile import ZipFile

import numpy as np

import figrecipe as fr


def main():
    """Compare an archive with the same figure saved as separate files."""
    output_dir = Path("01_bundle_format_out")
    output_dir.mkdir(exist_ok=True)

    x = np.arange(1, 6)
    y = x**2
    fig, ax = fr.subplots()
    ax.scatter(x, y, s=100, c="blue", label="Data points", id="measurements")
    ax.plot(x, y, "--", alpha=0.5, color="gray", label="Trend", id="trend")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Value")
    ax.set_title("Quadratic Growth")
    ax.legend()

    bundle = fr.save_bundle(
        fig, output_dir / "figure.zip", save_hitmap=True, verbose=False
    )
    print(f"Bundle saved to {bundle}")
    with ZipFile(bundle) as archive:
        for member in sorted(archive.namelist()):
            print(f"  {member}")

    _, _, data = fr.load_bundle(bundle)
    print(f"Bundle data has {len(data)} rows and columns {list(data.columns)}")

    replayed, _ = fr.reproduce(bundle)
    fr.save(replayed, output_dir / "reproduced.png")
    fr.save(fig, output_dir / "figure_yaml.png")


if __name__ == "__main__":
    main()
