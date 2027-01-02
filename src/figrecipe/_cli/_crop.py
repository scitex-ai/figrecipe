#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crop command - Crop image to content."""

from math import isfinite
from pathlib import Path
from typing import Optional

import click


@click.command()
@click.argument("image", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False),
    help=(
        "Output image filename (e.g., trimmed.png). Required if the default path is occupied. "
        "Use --overwrite to replace the input."
    ),
)
@click.option(
    "--margin",
    type=str,
    default="1mm",
    help="Margin around content (e.g., '2mm' or '10px'). Default: 1mm.",
)
@click.option(
    "--overwrite",
    is_flag=True,
    help="Overwrite the input file.",
)
def crop(
    image: str,
    output: Optional[str],
    margin: str,
    overwrite: bool,
) -> None:
    """Crop an image to its content area.

    IMAGE is a Pillow-supported raster image, such as PNG or JPEG.
    PDF input is not supported. The margin is uniform on all sides.
    Millimeter margins use the image's horizontal and vertical DPI,
    or 300 DPI if the image has no resolution metadata.

    \b
    Example:
      $ figrecipe crop figure.png
      $ figrecipe crop figure.png -o trimmed.png --margin 2mm
      $ figrecipe crop figure.png --overwrite --margin 5px
    """
    try:
        from PIL import UnidentifiedImageError

        from .. import crop as fr_crop
    except ImportError:
        raise click.ClickException(
            "Crop requires Pillow. Install with: pip install figrecipe[imaging]"
        ) from None

    image_path = Path(image)

    # Parse margin
    margin_mm = None
    margin_px = None

    try:
        if margin.endswith("mm"):
            margin_mm = float(margin[:-2])
        elif margin.endswith("px"):
            margin_px = int(margin[:-2])
        else:
            # Default to mm
            margin_mm = float(margin)
        if margin_mm is not None and not isfinite(margin_mm):
            raise ValueError
    except ValueError:
        raise click.ClickException(f"Invalid margin format: {margin}") from None

    # Determine output path
    if output:
        output_path = Path(output)
    elif overwrite:
        output_path = None  # Will overwrite in place
    else:
        output_path = image_path.with_stem(f"{image_path.stem}_cropped")

    if (
        not overwrite
        and output_path is not None
        and output_path.exists()
        and output_path.samefile(image_path)
    ):
        raise click.ClickException(
            "This output would overwrite the input. "
            "Use --overwrite or choose a different --output."
        )

    if (
        not output
        and output_path is not None
        and (output_path.exists() or output_path.is_symlink())
    ):
        raise click.ClickException(
            f"Default output '{output_path}' already exists. Choose a path with --output."
        )

    try:
        result = fr_crop(
            image_path,
            output_path=output_path,
            margin_mm=margin_mm,
            margin_px=margin_px,
            overwrite=overwrite,
        )
        click.echo(f"Cropped: {result}")
    except UnidentifiedImageError:
        raise click.ClickException(
            f"Could not read '{image_path}'. Use a raster image such as PNG or JPEG."
        ) from None
    except Exception as e:
        raise click.ClickException(f"Crop failed: {e}") from e
