#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""info command - Inspect recipe metadata."""

import json
from pathlib import Path

import click

from ._json_output import json_requested


@click.command()
@click.argument("source", type=click.Path(exists=True))
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON.",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    help="Show detailed information.",
)
def info(source: str, as_json: bool, verbose: bool) -> None:
    """Show information about a recipe.

    SOURCE is a YAML recipe file, an image with a same-stem YAML recipe beside
    it, an unpacked bundle directory, or a ZIP bundle containing a YAML recipe.
    You can inspect the metadata even when the recipe's data files are missing.

    \b
    Example:
      $ figrecipe info figure.yaml
      $ figrecipe info figure.zip
      $ figrecipe info figure.yaml --verbose
      $ figrecipe info figure.yaml --json
    """
    as_json = json_requested(as_json)

    from .._reproducer import get_recipe_info
    from .._utils._bundle import bundle_recipe_source

    source_path = Path(source)

    try:
        with bundle_recipe_source(source_path) as recipe_path:
            recipe_info = get_recipe_info(
                recipe_path, include_recipe_version=not as_json
            )
    except Exception as e:
        raise click.ClickException(
            f"Failed to load recipe from {source_path}: {e}"
        ) from e

    if as_json:
        click.echo(json.dumps(recipe_info, indent=2, default=str))
    else:
        _print_info(recipe_info, verbose)


def _print_info(info: dict, verbose: bool) -> None:
    """Print recipe info in human-readable format."""
    click.echo(f"Recipe Version: {info['recipe_version'] or 'unknown'}")
    click.echo(f"Figure ID: {info['id']}")
    click.echo(f"Created: {info['created']}")
    click.echo(f"Matplotlib: {info['matplotlib_version']}")
    click.echo(f"Figure Size: {info['figsize']} inches")
    click.echo(f"DPI: {info['dpi']}")
    click.echo(f"Axes Count: {info['n_axes']}")

    if verbose and info["calls"]:
        click.echo("\nCalls:")
        for call in info["calls"]:
            click.echo(f"  - {call['function']} ({call['id']})")
