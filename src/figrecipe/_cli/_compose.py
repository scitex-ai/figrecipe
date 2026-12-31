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
    help="Output path for composed figure.",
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
    from .._api._save_config import YAML_EXTENSIONS, resolve_save_paths
    from .._composition._layout_solver import solve_layout_to_mm
    from .._composition._source_parser import find_companion_recipe, is_image_file
    from .._reproducer._warnings import capture_replay_failures
    from .._utils._bundle import resolve_recipe_path

    if len(sources) < 2:
        raise click.ClickException("At least 2 source figures required.")

    output_path = Path(output)
    fig = None

    # Every panel keeps the size it was saved with.
    try:
        paths = [Path(s) for s in sources]
        paths = [resolve_recipe_path(p)[0] if p.is_dir() else p for p in paths]
        source_files = set(paths)
        for path in paths:
            if is_image_file(path) and (recipe := find_companion_recipe(path)):
                source_files.add(recipe)

        suffixes = tuple(suffix.lower() for suffix in output_path.suffixes[-2:])
        recipe_path = None
        if suffixes in {(".fig", ".zip"), (".plt", ".zip")}:
            destinations = (output_path,)
        else:
            image_path, recipe_path, _ = resolve_save_paths(output_path)
            destinations = (image_path, recipe_path)
        source_paths = {path.resolve() for path in source_files}
        if any(path.resolve() in source_paths for path in destinations):
            raise click.UsageError(
                "This output would overwrite a source file. Choose a different --output."
            )
        if recipe_path is not None:
            source_data_dirs = {
                _data_directory(path).resolve()
                for path in source_files
                if path.suffix.lower() in YAML_EXTENSIONS
                and _data_directory(path).is_dir()
            }
            if _data_directory(recipe_path).resolve() in source_data_dirs:
                raise click.UsageError(
                    "This output would write into a source data directory. "
                    "Choose a different --output."
                )

        panels = solve_layout_to_mm(
            [str(p) for p in paths], layout, cols=cols, recorded_sizes=True
        )
        with capture_replay_failures() as failures:
            fig, _ = fr_compose(sources=panels, dpi=dpi)
        if failures:
            raise click.ClickException(f"Replay was incomplete: {failures[0]}")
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
