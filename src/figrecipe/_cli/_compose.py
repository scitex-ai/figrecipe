#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compose command - Combine multiple figures."""

from pathlib import Path
from typing import Optional, Tuple

import click


@click.command()
@click.argument("sources", nargs=-1, type=click.Path(exists=True), required=True)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    required=True,
    help="Output filename for an image, YAML recipe, .plt.zip, or .fig.zip.",
)
@click.option(
    "--layout",
    type=click.Choice(["horizontal", "vertical", "grid"]),
    default="horizontal",
    help="Layout arrangement (default: horizontal).",
)
@click.option(
    "--cols",
    type=click.IntRange(min=1),
    help="Number of columns for grid layout.",
)
@click.option(
    "--dpi",
    type=click.IntRange(min=1),
    default=300,
    help="DPI for output (default: 300).",
)
def compose(
    sources: Tuple[str, ...],
    output: str,
    layout: str,
    cols: Optional[int],
    dpi: int,
) -> None:
    """Compose multiple figures into one.

    SOURCES are paths to YAML recipe files, images or recipe directories.
    A directory can contain recipe.yaml, recipe.yml, or a single YAML file.
    PDF and EPS inputs use a same-stem YAML recipe beside the export.
    Panels keep the size they were saved with.

    \b
    Example:
      $ figrecipe compose a.yaml b.yaml -o combined.png
      $ figrecipe compose *.yaml -o grid.png --layout grid --cols 3
      $ figrecipe compose top.yaml bot.yaml -o stack.pdf --layout vertical --dpi 600
    """
    import matplotlib.pyplot as plt

    from .. import compose as fr_compose
    from .. import save
    from .._api._save_config import (
        IMAGE_EXTENSIONS,
        YAML_EXTENSIONS,
        resolve_save_paths,
    )
    from .._composition._layout_solver import solve_layout_to_mm
    from .._composition._source_parser import find_companion_recipe, is_image_file
    from .._reproducer._warnings import capture_replay_failures
    from .._serializer._clew import collecting_inputs
    from .._utils._bundle import resolve_recipe_path

    if len(sources) < 2:
        raise click.ClickException("At least 2 source figures required.")

    output_path = Path(output)
    fig = None

    # Every panel keeps the size it was saved with.
    try:
        supplied_paths = [Path(source) for source in sources]
        paths = [
            resolve_recipe_path(path)[0]
            if path.is_dir() or path.suffix.lower() in {".pdf", ".eps"}
            else path
            for path in supplied_paths
        ]
        source_files = set(supplied_paths + paths)
        for path in paths:
            if is_image_file(path) and (recipe := find_companion_recipe(path)):
                source_files.add(recipe)

        suffixes = tuple(suffix.lower() for suffix in output_path.suffixes[-2:])
        output_data_dir = None
        if suffixes in {(".fig", ".zip"), (".plt", ".zip")}:
            destinations = (output_path,)
        else:
            suffix = output_path.suffix.lower()
            if suffix and suffix not in IMAGE_EXTENSIONS | YAML_EXTENSIONS:
                raise click.UsageError(
                    f"Unsupported output extension {suffix!r}. Choose an image filename, "
                    "a YAML recipe, .plt.zip, or .fig.zip."
                )
            image_path, recipe_path, _ = resolve_save_paths(output_path)
            destinations = (image_path, recipe_path, recipe_path.with_suffix(".tex"))
            output_data_dir = _data_directory(recipe_path).resolve()
        _check_source_paths(destinations, source_files)
        if output_data_dir is not None:
            source_data_dirs = {
                _data_directory(path).resolve()
                for path in source_files
                if path.suffix.lower() in YAML_EXTENSIONS
                and _data_directory(path).is_dir()
            }
            if output_data_dir in source_data_dirs:
                raise click.UsageError(
                    "This output would write into a source data directory. "
                    "Choose a different --output."
                )

        with collecting_inputs() as input_files, capture_replay_failures() as failures:
            panels = solve_layout_to_mm(
                [str(p) for p in paths], layout, cols=cols, recorded_sizes=True
            )
            fig, _ = fr_compose(sources=panels, dpi=dpi)
        if failures:
            raise click.ClickException(f"Replay was incomplete: {failures[0]}")
        if output_data_dir is not None:
            if any(Path(path).is_relative_to(output_data_dir) for path in input_files):
                raise click.UsageError(
                    "This output would write into a source data directory. "
                    "Choose a different --output."
                )
            if output_data_dir.is_dir():
                destinations += tuple(output_data_dir.iterdir())
        _check_source_paths(destinations, (*source_files, *input_files))
        saved_path, _, _ = save(fig, output_path, dpi=dpi)

        click.echo(f"Composed {len(panels)} figures: {saved_path}")

    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Composition failed: {e}") from e
    finally:
        if fig is not None:
            plt.close(fig.fig)


def _data_directory(recipe_path: Path) -> Path:
    return recipe_path.with_name(f"{recipe_path.stem}_data")


def _check_source_paths(destinations, sources):
    from .._api._save_config import paths_overlap

    if paths_overlap(destinations, sources):
        raise click.UsageError(
            "This output would overwrite a source file. Choose a different --output."
        )
