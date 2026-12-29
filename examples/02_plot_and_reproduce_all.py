#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Timestamp: "2026-01-25 04:26:38 (ywatanabe)"


"""Generate all supported plot types.

Uses FigRecipe's demo plotters to generate individual plots with millimetre
layout and automatic cropping.

Outputs are saved to ./02_plot_and_reproduce_all_out/plot_*.png.
See 03_composition.py for arranging multiple plots on one page.
"""

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import scitex as stx

import figrecipe as fr
from figrecipe._dev import list_plotters, run_all_demos


@stx.session
def main(
    CONFIG=stx.session.INJECTED,
    logger=stx.session.INJECTED,
    pixel_perfect: bool = True,
    tolerance: int = 0,
    full: bool = False,
):
    """Generate demo plots and their reproduced versions.

    Parameters
    ----------
    pixel_perfect : bool
        If True, verify each plot is pixel-perfect reproduced before proceeding.
        Stops immediately on first mismatch. Default: True.
    tolerance : int
        Maximum allowed pixel difference (0 = exact match). Default: 0.
    full : bool
        Run every registered demo. By default, run a representative subset.
    """
    output_dir = Path(CONFIG.SDIR_OUT)
    output_dir.mkdir(exist_ok=True)

    # Load SCITEX style (40x28mm axes, 1mm margins after crop)
    fr.load_style("SCITEX")

    plot_count = len(list_plotters(representative_only=not full))
    mode = f"all {plot_count} plots" if full else f"{plot_count} representative plots"
    logger.info(f"Generating {mode}...")
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Pixel-perfect mode: {pixel_perfect}, Tolerance: {tolerance}")
    if not full:
        logger.info("Use --full to run every registered demo.")

    # Run demos with pixel-perfect verification
    results = run_all_demos(
        fr,
        output_dir=output_dir,
        show=False,
        verbose=True,
        reproduce=True,
        pixel_perfect=pixel_perfect,
        tolerance=tolerance,
        representative_only=not full,
    )

    # Summary
    successes = sum(1 for r in results.values() if r["success"])
    failures = [name for name, r in results.items() if not r["success"]]
    logger.info(f"Generated {successes}/{len(results)} plots successfully")

    if failures:
        logger.warning(f"Failed plots ({len(failures)}):")
        for name in failures:
            logger.warning(f"  - {name}: {results[name]['error']}")

    return 0


if __name__ == "__main__":
    main()

# EOF
