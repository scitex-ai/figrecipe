#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hitmap command - Generate hitmap visualization from image comparison."""

from pathlib import Path
from typing import Optional

import click

from ._json_output import json_requested


@click.command("show-hitmap")
@click.argument("original", type=click.Path(exists=True))
@click.argument("reproduced", type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False),
    help=(
        "Output image filename, for example hitmap.png. Must differ from both inputs. "
        "Required if the default path is occupied."
    ),
)
@click.option(
    "--mode",
    type=click.Choice(["diff", "binary", "heatmap"]),
    default="diff",
    help="Visualization mode. Default: diff.",
)
@click.option(
    "--threshold",
    type=click.IntRange(0, 255),
    default=0,
    help="Maximum mean RGB difference per pixel (0-255). Default: 0.",
)
@click.option(
    "--no-bbox",
    is_flag=True,
    help="Disable bounding boxes around diff regions.",
)
@click.option(
    "--min-region",
    type=int,
    default=10,
    help="Minimum pixel area for bounding box. Default: 10.",
)
@click.option("--json", "as_json", is_flag=True, help="Emit JSON output.")
def hitmap(
    original: str,
    reproduced: str,
    output: Optional[str],
    mode: str,
    threshold: int,
    no_bbox: bool,
    min_region: int,
    as_json: bool,
) -> None:
    """Generate hitmap visualization from two images.

    ORIGINAL is the path to the original image.
    REPRODUCED is the path to the reproduced image.

    Each pixel difference is the mean absolute difference across the three RGB
    channels. Alpha (transparency) is ignored. Render both images on the same
    background to compare the visual effect of transparency.

    When the image sizes differ, the hitmap and statistics cover the
    overlapping area from the top-left corner.

    \b
    The hitmap shows pixel differences:
    - diff mode: Green=match, red intensity=difference magnitude
    - binary mode: Green=match, red=mismatch
    - heatmap mode: Colors show differences relative to the largest difference
      in the comparison. Matches use the lowest color before region boxes are
      drawn.

    \b
    Examples:
        figrecipe show-hitmap original.png reproduced.png
        figrecipe show-hitmap original.png reproduced.png -o hitmap.png --mode binary
        figrecipe show-hitmap original.png reproduced.png --threshold 5
    """
    as_json = json_requested(as_json)

    try:
        from .._utils._hitmap import create_hitmap
    except ImportError:
        raise click.ClickException(
            "Hitmap requires Pillow. Install with: pip install figrecipe[imaging]"
        ) from None

    original_path = Path(original)
    reproduced_path = Path(reproduced)

    # Determine output path
    if output:
        output_path = Path(output)
    else:
        output_path = original_path.with_stem(f"{original_path.stem}_hitmap")

    import json

    try:
        if output_path.exists() and any(
            output_path.samefile(input_path)
            for input_path in (original_path, reproduced_path)
        ):
            raise click.ClickException(
                f"Output '{output_path}' would overwrite an input image. "
                "Choose a different --output."
            )

        if not output and (output_path.exists() or output_path.is_symlink()):
            raise click.ClickException(
                f"Default output '{output_path}' already exists. Choose a path with --output."
            )

        _, stats = create_hitmap(
            original_path,
            reproduced_path,
            output_path=output_path,
            mode=mode,
            threshold=threshold,
            show_bbox=not no_bbox,
            min_region_area=min_region,
        )

        if as_json:
            click.echo(
                json.dumps({"output": str(output_path), "mode": mode, "stats": stats})
            )
        else:
            click.echo(f"Hitmap saved: {output_path}")
            click.echo(f"  Mode: {mode}")
            if "compared_size" in stats:
                ow, oh = stats["original_size"]
                rw, rh = stats["reproduced_size"]
                cw, ch = stats["compared_size"]
                click.echo(
                    f"  Image sizes differ (original {ow} × {oh}, "
                    f"reproduced {rw} × {rh}). "
                    f"Hitmap compared only the {cw} × {ch} overlap."
                )
            click.echo(f"  Diff regions: {stats['num_regions']}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Hitmap generation failed: {e}") from e
