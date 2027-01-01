#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reproduce command - Recreate figure from recipe."""

from pathlib import Path
from typing import Optional

import click

from ._image_format import check_output_format, image_format_option


@click.command()
@click.argument("source", type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False),
    help="Output image filename. By default, replace the last suffix of a file, "
    "or append to the full name of a directory, using .reproduced.png.",
)
@image_format_option
@click.option(
    "--dpi",
    type=click.IntRange(min=1),
    help="DPI override for raster output. Defaults to the saved resolution, or 300 for older recipes.",
)
@click.option(
    "--show",
    is_flag=True,
    help="Display the figure. With --output, save it before displaying.",
)
@click.option(
    "--allow-tex",
    is_flag=True,
    help="Draw a recipe that uses LaTeX text with the LaTeX of this machine.",
)
def reproduce(
    source: str,
    output: Optional[str],
    fmt: Optional[str],
    dpi: Optional[int],
    show: bool,
    allow_tex: bool,
) -> None:
    """Reproduce a figure from a saved recipe or bundle.

    SOURCE is a YAML recipe file, an image with an accompanying YAML recipe,
    an unpacked bundle directory, or a ZIP bundle.

    Use a different output stem to preserve the source recipe and its data.

    \b
    Example:
      $ figrecipe reproduce figure.yaml
      $ figrecipe reproduce figure.plt.zip
        Saves figure.plt.reproduced.png next to the bundle.
      $ figrecipe reproduce figure.zip -o replayed.png
      $ figrecipe reproduce figure.yaml -o out.pdf -f pdf --dpi 600
      $ figrecipe reproduce figure.yaml --show
    """
    import matplotlib.pyplot as plt

    from .. import reproduce as fr_reproduce
    from .._api._save_config import RASTER_EXTENSIONS, paths_overlap, resolve_save_paths
    from .._api._separate_legend import separate_legend_paths
    from .._reproducer._warnings import capture_replay_failures
    from .._serializer._derived_sources import declared_sources
    from .._serializer._save import _assemble_caption_text
    from .._serializer._utils import can_reuse_data_links
    from .._utils._bundle import resolve_recipe_path

    source_path = Path(source)
    save_output = not show or output is not None

    try:
        if save_output:
            output_path = _image_output(source_path, output, fmt)
            source_paths = {source_path.resolve()}
            if source_path.suffix.lower() != ".zip" or source_path.is_dir():
                recipe_path, _ = resolve_recipe_path(source_path)
                resolved_recipe = recipe_path.resolve()
                source_paths.add(resolved_recipe)
                # Protect the shared output stems beside a recipe and its alias.
                source_paths.add(recipe_path.with_suffix(".yaml").resolve())
                source_paths.add(resolved_recipe.with_suffix(".yaml").resolve())
            output_image, output_recipe, _ = resolve_save_paths(output_path)
            for path in (output_image, output_recipe):
                if path.is_dir():
                    raise click.UsageError(
                        f"Output '{path}' is a directory. Choose a different --output."
                    )
            if paths_overlap((output_image,), (output_recipe,)):
                raise click.UsageError(
                    "Image and recipe outputs conflict. Choose a different --output."
                )
            destinations = (
                output_image,
                output_recipe,
                output_recipe.with_suffix(".tex"),
            )
            if paths_overlap(destinations, source_paths):
                raise click.UsageError(
                    "This output would overwrite a source file. Choose a different --output."
                )
        with capture_replay_failures() as failures:
            fig, _ = fr_reproduce(source_path, allow_tex=allow_tex)
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Failed to reproduce: {e}") from e

    try:
        if failures:
            raise click.ClickException(f"Replay was incomplete: {failures[0]}")
        if save_output:
            inputs = declared_sources(fig) or ()
            if paths_overlap(
                (output_recipe.with_suffix(".tex"),), (output_image, output_recipe)
            ) and _assemble_caption_text(fig.record):
                raise click.UsageError(
                    "Caption and figure outputs conflict. Choose a different --output."
                )
            data_dir = output_recipe.with_name(f"{output_recipe.stem}_data").resolve()
            if any(Path(input_path).is_relative_to(data_dir) for input_path in inputs):
                raise click.UsageError(
                    "This output would write into a source data directory. "
                    "Choose a different --output."
                )
            existing_data = tuple(data_dir.iterdir()) if data_dir.is_dir() else ()
            # The array writer preserves existing file symlinks, reusing those
            # that already point to the required data.
            writable_data = existing_data
            if can_reuse_data_links():
                writable_data = tuple(
                    path
                    for path in existing_data
                    if not (path.is_symlink() and path.is_file())
                )
            legend_paths = tuple(
                path
                for pair in separate_legend_paths(fig, output_image)
                for path in pair
            )
            if paths_overlap(legend_paths, source_paths) or paths_overlap(
                (*destinations, *writable_data, *legend_paths), inputs
            ):
                raise click.UsageError(
                    "This output would overwrite a source file. Choose a different --output."
                )
            for index, path in enumerate(legend_paths):
                if (
                    path.is_dir()
                    or path.resolve().is_relative_to(data_dir)
                    or paths_overlap(
                        (path,), (*destinations, *existing_data, *legend_paths[:index])
                    )
                ):
                    raise click.UsageError(
                        f"Legend output conflicts with another path: {path}. "
                        "Choose a different --output."
                    )
            if dpi is None:
                record = getattr(fig, "record", None)
                raster = output_image.suffix.lower() in RASTER_EXTENSIONS
                dpi = (getattr(record, "output_dpi", None) if raster else None) or 300
            saved = fig.savefig(output_path, dpi=dpi)
            image_path = saved[0] if isinstance(saved, tuple) else output_path
            click.echo(f"Saved: {image_path}")
        if show:
            plt.show()
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Failed to save the reproduced figure: {e}") from e
    finally:
        plt.close(getattr(fig, "fig", fig))


def _image_output(source: Path, output: Optional[str], fmt: Optional[str]) -> Path:
    from .._api._save_config import IMAGE_EXTENSIONS

    if output is None:
        suffix = f".reproduced.{fmt or 'png'}"
        if source.is_dir():
            if source.name in ("", ".."):
                source = source.resolve()
            if not source.name:
                return source / f"recipe{suffix}"
            return source.with_name(f"{source.name}{suffix}")
        return source.with_suffix(suffix)
    path = Path(output)
    suffix = path.suffix.lower()
    if not suffix:
        return path.with_suffix(f".{fmt or 'png'}")
    check_output_format(suffix, fmt)
    if suffix not in IMAGE_EXTENSIONS:
        raise click.UsageError(
            f"Unsupported output extension {suffix!r}. Choose an image filename."
        )
    return path
