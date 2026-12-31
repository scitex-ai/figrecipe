#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""convert command - Convert between formats."""

from pathlib import Path
from typing import Optional

import click


@click.command()
@click.argument("source", type=click.Path(exists=True))
@click.option(
    "-f",
    "--format",
    "fmt",
    type=click.Choice(["png", "pdf", "svg", "yaml"]),
    required=True,
    help="Target format.",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Output path. A missing extension is added from --format.",
)
@click.option(
    "--dpi",
    type=click.IntRange(min=1),
    default=300,
    help="DPI for raster output (default: 300).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Print what would be written without writing.",
)
@click.option(
    "-y",
    "--yes",
    is_flag=True,
    help="Suppress interactive confirmation (assume yes).",
)
def convert(
    source: str,
    fmt: str,
    output: Optional[str],
    dpi: int,
    dry_run: bool,
    yes: bool,
) -> None:
    """Convert between figure formats.

    SOURCE is a .yaml or .yml recipe or a PNG image.
    Recipes can be exported as PNG, PDF, SVG or YAML. PNG inputs support PNG and PDF.
    YAML copies in another directory may link back to the original data files.

    \b
    Example:
      $ figrecipe convert figure.yaml -f png
      $ figrecipe convert figure.yaml -f pdf -o paper/figs/main.pdf --dpi 600
      $ figrecipe convert figure.png -f pdf --dry-run
    """
    source_path = Path(source)
    suffix = source_path.suffix.lower()
    is_recipe = suffix in {".yaml", ".yml"}
    if not is_recipe:
        if suffix != ".png":
            raise click.ClickException(
                f"Unsupported source format: {source_path.suffix}"
            )
        if fmt == "svg":
            raise click.ClickException(
                "Cannot convert raster image to SVG. Use a recipe file instead."
            )
        if fmt == "yaml":
            raise click.ClickException(
                "Cannot convert image to YAML. Use a recipe file instead."
            )

    expected_suffix = f".{fmt}"
    output_path = Path(output) if output else source_path.with_suffix(expected_suffix)
    suffix = output_path.suffix.lower()
    if not suffix:
        output_path = output_path.with_suffix(expected_suffix)
    elif suffix != expected_suffix and not (fmt == "yaml" and suffix == ".yml"):
        raise click.UsageError(
            f"Output extension {suffix!r} does not match --format {fmt}."
        )

    if output_path.exists() and output_path.samefile(source_path):
        raise click.UsageError(
            "This output would overwrite the input. Choose a different --output."
        )

    if dry_run:
        click.echo(
            f"DRY RUN — would convert {source_path} -> {output_path} (dpi={dpi})"
        )
        return

    # Handle different source types
    if is_recipe:
        _convert_from_recipe(source_path, output_path, fmt, dpi)
    else:
        _convert_image(source_path, output_path, fmt, dpi)


def _convert_from_recipe(source: Path, output: Path, fmt: str, dpi: int) -> None:
    """Render a recipe as an image or write it as YAML at another path."""
    import matplotlib.pyplot as plt

    from .. import reproduce
    from .._reproducer._warnings import capture_replay_failures

    fig = None
    try:
        if fmt == "yaml":
            import shutil

            from .._serializer import load_recipe, save_recipe

            record = load_recipe(source)
            if (
                source.parent.resolve()
                == source.resolve().parent
                == output.parent.resolve()
            ):
                shutil.copy(source, output)
            else:
                save_recipe(record, output)
        else:
            with capture_replay_failures() as failures:
                fig, _ = reproduce(source)
            if failures:
                raise click.ClickException(f"Replay was incomplete: {failures[0]}")
            fig.savefig(output, dpi=dpi, save_recipe=False, image_format=fmt)

        click.echo(f"Converted: {output}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Conversion failed: {e}") from e
    finally:
        if fig is not None:
            plt.close(getattr(fig, "fig", fig))


def _convert_image(source: Path, output: Path, fmt: str, dpi: int) -> None:
    """Convert between image formats."""
    try:
        from PIL import Image

        img = Image.open(source)

        if fmt == "pdf":
            img.save(output, "PDF", resolution=dpi)
        else:
            img.save(output, fmt.upper())

        click.echo(f"Converted: {output}")

    except ImportError:
        raise click.ClickException(
            "Image conversion requires Pillow. Install with: pip install figrecipe[imaging]"
        ) from None
    except Exception as e:
        raise click.ClickException(f"Conversion failed: {e}") from e
