#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""diff command - Compare two images and report differences."""

import click

from ._json_output import json_requested


@click.command()
@click.argument("original", type=click.Path(exists=True))
@click.argument("reproduced", type=click.Path(exists=True))
@click.option(
    "--threshold",
    type=click.IntRange(0, 255),
    default=0,
    help="Maximum mean RGB difference per pixel (0-255). Default: 0.",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Output statistics as JSON.",
)
@click.option(
    "--fail-on-mismatch",
    is_flag=True,
    help="Exit with status 1 if the images differ. Still print the comparison.",
)
@click.pass_context
def diff(
    ctx: click.Context,
    original: str,
    reproduced: str,
    threshold: int,
    json_output: bool,
    fail_on_mismatch: bool,
) -> None:
    """Compare two images and report pixel differences.

    ORIGINAL is the path to the original image.
    REPRODUCED is the path to the reproduced image.

    Each pixel difference is the mean absolute difference across the three RGB
    channels. Alpha (transparency) is ignored. Render both images on the same
    background to compare the visual effect of transparency.

    Images of different sizes are reported as a mismatch. For these images,
    pixel statistics cover the overlapping area from the top-left corner.
    By default, a completed comparison exits with status 0.
    For visualization, use 'figrecipe show-hitmap'.

    \b
    Examples:
        figrecipe diff original.png reproduced.png
        figrecipe diff original.png reproduced.png --threshold 5
        figrecipe diff original.png reproduced.png --json
        figrecipe --json diff original.png reproduced.png
    """
    json_output = json_requested(json_output)

    try:
        from .._utils._hitmap import _load_rgb_image, compute_diff_stats
    except ImportError:
        raise click.ClickException(
            "Diff requires Pillow. Install with: pip install figrecipe[imaging]"
        ) from None

    try:
        original_image = _load_rgb_image(original)
        reproduced_image = _load_rgb_image(reproduced)
        original_height, original_width = original_image.shape[:2]
        reproduced_height, reproduced_width = reproduced_image.shape[:2]
        original_size = (original_width, original_height)
        reproduced_size = (reproduced_width, reproduced_height)
        same_size = original_size == reproduced_size
        stats = compute_diff_stats(original_image, reproduced_image, threshold=threshold)
        is_match = same_size and stats["mismatch_pixels"] == 0

        if json_output:
            import json

            output_stats = {
                "match_ratio": stats["match_ratio"],
                "mismatch_ratio": stats["mismatch_ratio"],
                "match_pixels": stats["match_pixels"],
                "mismatch_pixels": stats["mismatch_pixels"],
                "total_pixels": stats["total_pixels"],
                "max_diff": stats["max_diff"],
                "mean_diff": stats["mean_diff"],
                "mse": stats["mse"],
                "is_match": is_match,
            }
            if not same_size:
                output_stats.update(original_size=original_size, reproduced_size=reproduced_size)
            click.echo(json.dumps(output_stats, indent=2))
        else:
            # Human-readable output
            status = (
                click.style("MATCH", fg="green")
                if is_match
                else click.style("MISMATCH", fg="red")
            )

            click.echo(f"Comparison: {status}")
            if not same_size:
                click.echo(
                    f"  Image sizes differ: original {original_width}x{original_height}, "
                    f"reproduced {reproduced_width}x{reproduced_height}. "
                    "Statistics cover the overlapping area."
                )
            click.echo(
                f"  Match ratio:     {stats['match_ratio']:.4f} ({stats['match_pixels']:,} pixels)"
            )
            click.echo(
                f"  Mismatch ratio:  {stats['mismatch_ratio']:.4f} ({stats['mismatch_pixels']:,} pixels)"
            )
            click.echo(f"  Max difference:  {stats['max_diff']:.1f}")
            click.echo(f"  Mean difference: {stats['mean_diff']:.4f}")
            click.echo(f"  MSE:             {stats['mse']:.4f}")

    except Exception as e:
        raise click.ClickException(f"Comparison failed: {e}") from e

    if fail_on_mismatch and not is_match:
        ctx.exit(1)
