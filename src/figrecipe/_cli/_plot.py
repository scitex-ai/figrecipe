#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plot command - Create figures from declarative YAML/JSON specs."""

import json
from pathlib import Path
from typing import Optional

import click


@click.command()
@click.argument("spec", type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Output path (default: spec_name.png).",
)
@click.option(
    "-f",
    "--format",
    "fmt",
    type=click.Choice(["png", "pdf", "svg"]),
    help="Output format. Inferred from the output extension, or PNG by default.",
)
@click.option(
    "--dpi",
    type=click.IntRange(min=1),
    default=300,
    help="DPI for raster output (default: 300).",
)
@click.option(
    "--style",
    type=str,
    default=None,
    help="Style preset to apply.",
)
@click.option(
    "--show",
    is_flag=True,
    help="Display the figure. Export only when --output or --save-recipe is also given.",
)
@click.option(
    "--save-recipe",
    is_flag=True,
    help="Also save a FigRecipe YAML recipe. The default output avoids overwriting the spec.",
)
def plot(
    spec: str,
    output: Optional[str],
    fmt: Optional[str],
    dpi: int,
    style: Optional[str],
    show: bool,
    save_recipe: bool,
) -> None:
    """Create a figure from a declarative YAML/JSON spec.

    SPEC is a YAML or JSON file defining the plot structure.
    In local use, relative data_file paths are looked up in the working
    directory first, then beside the spec.

    \b
    Example:
      $ figrecipe plot spec.yaml
      $ figrecipe plot spec.yaml -o out.pdf -f pdf --dpi 600
      $ figrecipe plot spec.yaml --style SCITEX --save-recipe

    \b
    Example spec (YAML):
        figure:
          width_mm: 80
          height_mm: 60
        plots:
          - type: line
            x: [1, 2, 3, 4, 5]
            y: [1, 4, 9, 16, 25]
            color: blue
            label: "quadratic"
        xlabel: "X"
        ylabel: "Y"
        title: "My Plot"
    """
    from .._api._plot import create_figure_from_spec
    from .._host._hosting import is_hosted

    spec_path = Path(spec)

    # Load spec
    try:
        spec_data = _load_spec(spec_path)
    except Exception as e:
        raise click.ClickException(f"Failed to load spec: {e}") from e

    if not isinstance(spec_data, dict):
        raise click.ClickException(
            f"{spec_path} needs a top-level mapping. See 'figrecipe plot --help'."
        )
    figure_config = spec_data.get("figure", {})
    if not isinstance(figure_config, dict):
        raise click.ClickException(
            f"In {spec_path}, 'figure' must be a mapping of figure settings."
        )

    # Apply style override from CLI
    if style:
        figure_config["style"] = style
        spec_data["figure"] = figure_config

    # Determine output path
    default_suffix = f".{fmt or 'png'}"
    output_path = None
    if output:
        output_path = Path(output)
        suffix = output_path.suffix.lower()
        if not suffix:
            output_path = output_path.with_suffix(default_suffix)
        elif fmt and suffix != default_suffix:
            raise click.UsageError(
                f"Output extension {suffix!r} does not match --format {fmt}."
            )
    elif not show or save_recipe:
        output_path = spec_path.with_suffix(default_suffix)
        if save_recipe and spec_path.suffix.lower() == ".yaml":
            output_path = output_path.with_stem(f"{output_path.stem}.plot")

    if output_path is not None:
        destinations = (output_path,)
        if save_recipe:
            from .._api._save_config import resolve_save_paths

            destinations = resolve_save_paths(output_path)[:2]
        if spec_path.resolve() in (path.resolve() for path in destinations):
            raise click.ClickException(
                "This output would overwrite the input spec. Choose a different --output."
            )

    try:
        plot_entries = _get_plot_entries(spec_data)
    except ValueError as e:
        raise click.ClickException(f"In {spec_path}, {e}") from e

    # Create figure
    try:
        if not is_hosted():
            _resolve_local_csv_paths(plot_entries, spec_path.parent)
        result = create_figure_from_spec(
            spec_data,
            output_path=output_path,
            dpi=dpi,
            save_recipe=save_recipe,
            show=show,
            data_directory=spec_path.parent,
        )
    except Exception as e:
        raise click.ClickException(f"Failed to create figure: {e}") from e

    if output_path is not None:
        click.echo(f"Saved: {result['image_path']}")
        if save_recipe and result.get("recipe_path"):
            click.echo(f"Recipe: {result['recipe_path']}")


def _get_plot_entries(spec_data: dict) -> list[dict]:
    """Validate the active sections and collect their plot mappings."""
    if "plots" in spec_data:
        return _mapping_list(spec_data["plots"], "plots")

    axes = spec_data.get("axes")
    panels = _mapping_list(axes, "axes") if axes is not None else []
    section = "axes"
    if not panels and "subplots" in spec_data:
        section = "subplots"
        panels = _mapping_list(spec_data[section], section)

    plots = []
    for index, panel in enumerate(panels):
        plots.extend(_mapping_list(panel.get("plots", []), f"{section}[{index}].plots"))
    return plots


def _mapping_list(entries: object, section: str) -> list[dict]:
    if not isinstance(entries, list):
        raise ValueError(f"{section} must be a list of mappings.")
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"{section}[{index}] must be a mapping.")
    return entries


def _resolve_local_csv_paths(plot_entries: list[dict], directory: Path) -> None:
    for plot_spec in plot_entries:
        data_file = plot_spec.get("data_file")
        if not isinstance(data_file, str) or not data_file:
            continue
        path = Path(data_file)
        beside_spec = directory / path
        if not path.is_absolute() and not path.exists() and beside_spec.is_file():
            plot_spec["data_file"] = str(beside_spec)


def _load_spec(path: Path) -> dict:
    """Load YAML or JSON spec file."""
    from ruamel.yaml import YAML

    content = path.read_text()
    yaml_parser = YAML(typ="safe")

    if path.suffix.lower() in (".yaml", ".yml"):
        return yaml_parser.load(content)
    elif path.suffix.lower() == ".json":
        return json.loads(content)
    else:
        # Try YAML first, then JSON
        try:
            return yaml_parser.load(content)
        except Exception:
            return json.loads(content)
