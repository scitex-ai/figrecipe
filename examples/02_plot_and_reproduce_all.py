#!/usr/bin/env python3
# stx-allow-file: STX-S001 (reason: standalone gallery using deterministic synthetic demo plotters)
# stx-allow-file: STX-S003 (reason: standalone gallery command retains flags without a SciTeX session)
"""Generate and replay a representative set of FigRecipe plots.

Uses FigRecipe's demo plotters to generate individual plots with millimetre
layout and automatic cropping.

Outputs are saved to ./02_plot_and_reproduce_all_out/plot_*.png.
See 03_composition.py for arranging multiple plots on one page.
"""

import argparse
import sys
from pathlib import Path


def main():
    """Parse gallery options and return the run status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-pixel-perfect",
        "-p",
        "--pixel-perfect",
        dest="pixel_perfect",
        action="store_false",
        help="Skip pixel comparison. The legacy -p and --pixel-perfect flags also skip it.",
    )
    parser.add_argument(
        "-t",
        "--tolerance",
        type=int,
        default=0,
        help="Maximum allowed pixel difference during comparison (default: 0).",
    )
    parser.add_argument(
        "-f",
        "--full",
        action="store_true",
        help="Run every registered demo instead of the representative subset.",
    )
    args = parser.parse_args()
    if args.tolerance < 0:
        parser.error("--tolerance must be nonnegative")

    output_dir = Path("02_plot_and_reproduce_all_out")
    try:
        import matplotlib

        import figrecipe as fr
        from figrecipe._dev import list_plotters, run_all_demos

        matplotlib.use("Agg")
        if not list_plotters(representative_only=not args.full):
            print(
                "No plot demos selected. Check FIGRECIPE_DEV_REPRESENTATIVE_PLOTS.",
                file=sys.stderr,
            )
            return 1

        fr.load_style("SCITEX")
        print(f"Output directory: {output_dir.resolve()}", flush=True)
        results = run_all_demos(
            fr,
            output_dir=output_dir,
            reproduce=True,
            pixel_perfect=args.pixel_perfect,
            tolerance=args.tolerance,
            representative_only=not args.full,
        )
    except (ImportError, OSError, RuntimeError, AssertionError) as error:
        print(f"Plot overview failed: {error}", file=sys.stderr)
        return 1

    failures = {
        name: result["error"]
        for name, result in results.items()
        if not result["success"]
    }
    if failures:
        print(f"Failed plots ({len(failures)}):", file=sys.stderr)
        for name, error in failures.items():
            print(f"  {name}: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

# EOF
