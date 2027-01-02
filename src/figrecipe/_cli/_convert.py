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
    type=click.Path(dir_okay=False),
    help="Output filename. Creates missing parent folders and adds an extension if absent.",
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
    help="Allow replacing an existing default output.",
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
    When converting PNG to PNG, --dpi sets resolution metadata and keeps the pixel dimensions.
    YAML copies in another directory may link back to the original data files.
    Without --output, the result goes beside the source. Use --yes to replace an
    existing default output, or choose a path with --output.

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

    if output_path.is_dir():
        raise click.UsageError(
            "The output path is a directory. Choose a different --output."
        )
    if output_path.exists() and output_path.samefile(source_path):
        raise click.UsageError(
            "This output would overwrite the input. Choose a different --output."
        )
    if not output and not yes and (output_path.exists() or output_path.is_symlink()):
        raise click.UsageError(
            f"Default output '{output_path}' already exists. "
            "Use --yes to replace it or choose a path with --output."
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


def _copy_recipe(source: Path, output: Path) -> None:
    """Copy a recipe and its editor overrides, relocating data when needed."""
    from .._api._save_config import paths_overlap
    from .._host._project_files import replace_file
    from .._serializer import load_recipe, save_recipe
    from .._serializer._clew import collecting_inputs

    with collecting_inputs() as inputs:
        record = load_recipe(source)
    same_directory = (
        source.parent.resolve() == source.resolve().parent == output.parent.resolve()
    )
    source_overrides = source.with_suffix(".overrides.json")
    output_overrides = output.with_suffix(".overrides.json")
    has_overrides = source_overrides.is_file()
    if not has_overrides and output_overrides.exists():
        raise click.UsageError(
            "The output has existing editor overrides. Choose a different --output."
        )
    copy_overrides = (
        has_overrides and source_overrides.resolve() != output_overrides.resolve()
    )
    if copy_overrides and output_overrides.is_dir():
        raise click.UsageError(
            "The editor overrides path is a directory. Choose a different --output."
        )
    destinations = [output]
    if has_overrides:
        inputs.append(str(source_overrides))
    if copy_overrides:
        destinations.append(output_overrides)
    if not same_directory:
        data_dir = output.with_name(f"{output.stem}_data")
        destinations.append(output.with_suffix(".tex"))
        if data_dir.is_dir():
            destinations.extend(data_dir.iterdir())
    if paths_overlap(destinations, inputs):
        raise click.UsageError(
            "This output would overwrite the input. Choose a different --output."
        )

    if same_directory:
        replace_file(output, source.read_bytes())
    else:
        save_recipe(record, output)
    if copy_overrides:
        replace_file(output_overrides, source_overrides.read_bytes())


def _convert_from_recipe(source: Path, output: Path, fmt: str, dpi: int) -> None:
    """Render a complete image or relocate a YAML recipe."""
    import matplotlib.pyplot as plt

    from .. import reproduce
    from .._api._save_config import paths_overlap
    from .._reproducer._warnings import capture_replay_failures
    from .._serializer._derived_sources import declared_sources

    fig = None
    try:
        if fmt == "yaml":
            _copy_recipe(source, output)
        else:
            with capture_replay_failures() as failures:
                fig, _ = reproduce(source)
            if failures:
                raise click.ClickException(f"Replay was incomplete: {failures[0]}")
            if paths_overlap([output], declared_sources(fig) or ()):
                raise click.UsageError(
                    "This output would overwrite the input. Choose a different --output."
                )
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

        with Image.open(source) as img:
            output.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "pdf":
                img.save(output, "PDF", resolution=dpi)
            else:
                img.save(output, fmt.upper(), dpi=(dpi, dpi))

        click.echo(f"Converted: {output}")

    except ImportError:
        raise click.ClickException(
            "Image conversion requires Pillow. Install with: pip install figrecipe[imaging]"
        ) from None
    except Exception as e:
        raise click.ClickException(f"Conversion failed: {e}") from e
