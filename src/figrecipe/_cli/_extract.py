#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract command - Extract plotted data from recipes."""

import csv
import json
from pathlib import Path
from typing import Optional

import click


@click.command()
@click.argument("source", type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Output directory for extracted data.",
)
@click.option(
    "-f",
    "--format",
    "fmt",
    type=click.Choice(["csv", "npz", "json"]),
    default="csv",
    help="Data format (default: csv).",
)
@click.option(
    "--axes",
    type=str,
    help="Axes key to extract (e.g., r0c0 or legacy ax_0_0).",
)
def extract(
    source: str,
    output: Optional[str],
    fmt: str,
    axes: Optional[str],
) -> None:
    """Extract plotted data arrays from a recipe.

    SOURCE is a YAML recipe file or an unpacked bundle directory.

    Repeated trace IDs receive unused numeric suffixes such as -2.

    For groups of different lengths, CSV uses a column per group and NPZ uses
    an array per group. Names are numbered from zero, such as x_0 and x_1.

    \b
    Example:
      $ figrecipe extract figure.yaml
      $ figrecipe extract figure_bundle/ -f json
      $ figrecipe extract figure.yaml -f json -o extracted/
      $ figrecipe extract figure.yaml --axes r0c0 -f npz
    """

    from .. import extract_data
    from .._utils._bundle import resolve_recipe_path

    source_path = Path(source)

    try:
        if source_path.is_dir():
            recipe_path, _ = resolve_recipe_path(source_path)
            output_stem = source_path.name
        else:
            recipe_path = source_path
            output_stem = source_path.stem
        data = extract_data(recipe_path, axes=axes)
    except Exception as e:
        raise click.ClickException(f"Failed to extract data: {e}") from e

    if not data:
        if axes is None:
            click.echo("No data found in recipe.")
        else:
            click.echo(f"No plotted data found on axes {axes!r}.")
        return

    # Determine output directory
    if output:
        output_dir = Path(output)
    else:
        output_dir = source_path.parent / f"{output_stem}_data"

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise click.ClickException(
            f"Could not create output directory '{output_dir}' ({exc.strerror}). "
            "Choose a different directory with --output."
        ) from exc

    # Export data
    save = {"csv": _save_csv, "json": _save_json, "npz": _save_npz}[fmt]
    for call_id, call_data in data.items():
        destination = output_dir / f"{call_id}.{fmt}"
        try:
            save(destination, call_data)
        except OSError as exc:
            raise click.ClickException(
                f"Could not write extracted data to '{destination}' ({exc.strerror}). "
                "Choose a different directory with --output."
            ) from exc

        click.echo(f"Extracted: {call_id}")

    click.echo(f"\nData saved to: {output_dir}")


def _save_json(path: Path, data: dict) -> None:
    """Save data as JSON."""
    from .._serializer._utils import _convert_numpy_types

    encoded = json.dumps(_convert_numpy_types(data), indent=2)
    path.write_text(encoded, encoding="utf-8")


def _export_fields(data: dict) -> dict:
    """Give each group of a ragged plot argument its own export field."""
    from .._serializer._utils import claim_data_name

    fields = {}
    names = set(data)
    for name, value in data.items():
        if isinstance(value, list):
            # The extraction API represents unequal groups as a list of arrays.
            for index, group in enumerate(value):
                key = claim_data_name(f"{name}_{index}", names, "_")
                fields[key] = group
        else:
            fields[name] = value
    return fields


def _save_npz(path: Path, data: dict) -> None:
    """Save data as NPZ."""
    import numpy as np

    np.savez(path, **_export_fields(data))


def _save_csv(path: Path, data: dict) -> None:
    """Save data as CSV."""
    import numpy as np

    # Try to create a table from the data
    arrays = {
        name: np.asarray(value).ravel()
        for name, value in _export_fields(data).items()
        if hasattr(value, "__len__")
    }

    if not arrays:
        return

    max_len = max(len(array) for array in arrays.values())
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(arrays)
        for i in range(max_len):
            writer.writerow(
                str(array[i]) if i < len(array) else "" for array in arrays.values()
            )
