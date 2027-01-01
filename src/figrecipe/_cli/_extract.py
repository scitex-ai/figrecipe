#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract command - Extract plotted data from recipes."""

import csv
import json
from collections.abc import Collection
from pathlib import Path
from typing import Optional
from unicodedata import normalize

import click

_FILENAME_TRANSLATION = str.maketrans("/\\:", "---")


@click.command()
@click.argument("source", type=click.Path(exists=True))
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Output directory. Defaults to a sibling named for the source, "
    "using its file stem or directory name plus _data. "
    "Existing exports there may be replaced when you set --output.",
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

    SOURCE is a YAML recipe file, an image with a same-stem YAML recipe beside
    it, an unpacked bundle directory, or a ZIP bundle containing a YAML recipe.

    Slashes, backslashes, and colons in trace IDs become hyphens in filenames.
    When export names collide, including case or Unicode spelling differences,
    the CLI adds unused numeric suffixes such as -2.
    Existing files at default export paths are preserved.

    For groups of different lengths, CSV uses a column per group and NPZ uses
    an array per group. Names are numbered from zero, such as x_0 and x_1.
    CSV puts asymmetric errors in separate columns, such as yerr_lower
    and yerr_upper, on the same rows as their plotted points.

    \b
    Example:
      $ figrecipe extract figure.yaml
      $ figrecipe extract figure.png -o extracted/
      $ figrecipe extract figure_bundle/ -f json
      $ figrecipe extract figure.plt.zip
        Writes one CSV per trace in figure.plt_data/ next to the bundle.
      $ figrecipe extract figure.plt.zip -o extracted/
      $ figrecipe extract figure.yaml -f json -o extracted/
      $ figrecipe extract figure.yaml --axes r0c0 -f npz
    """

    from .. import extract_data
    from .._serializer._clew import collecting_inputs

    source_path = Path(source)

    is_directory = False
    with collecting_inputs() as inputs:
        try:
            is_directory = source_path.is_dir()
            if is_directory and source_path.name in ("", ".."):
                source_path = source_path.resolve()
            output_stem = (
                (source_path.name or "recipe") if is_directory else source_path.stem
            )
            data = extract_data(source_path, axes=axes)
        except Exception as e:
            # Once the loader has selected a YAML in a directory, name that file.
            error_path = inputs[0] if is_directory and inputs else source_path
            raise click.ClickException(
                f"Failed to extract data from '{error_path}': {e}"
            ) from e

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

    destinations = _export_destinations(data.keys(), output_dir, fmt)
    try:
        input_files = {_file_identity(Path(path)) for path in inputs}
        input_files.add(_file_identity(source_path))
        input_files.discard(None)
        seen: dict[tuple[int, int] | Path, Path] = {}
        for destination in destinations.values():
            identity = _file_identity(destination)
            if identity in input_files:
                raise click.UsageError(
                    f"Export would overwrite a recipe input: '{destination}'. "
                    "Choose a different directory with --output."
                )
            if not output and (destination.exists() or destination.is_symlink()):
                raise _existing_default_output(destination)
            if destination.is_dir():
                raise click.ClickException(
                    f"Could not write extracted data to '{destination}' (is a directory). "
                    "Choose a different directory with --output."
                )
            # A dangling symlink can share a target before there is an inode.
            key = identity if identity is not None else destination.resolve()
            if key in seen:
                raise click.UsageError(
                    f"Export paths refer to the same file: '{seen[key]}' and "
                    f"'{destination}'. Choose a different directory with --output."
                )
            seen[key] = destination
    except (OSError, RuntimeError) as exc:
        raise click.ClickException(f"Could not check export paths: {exc}") from exc

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise click.ClickException(
            f"Could not create output directory '{output_dir}' ({exc.strerror}). "
            "Choose a different directory with --output."
        ) from exc

    # Export data
    save = {"csv": _save_csv, "json": _save_json, "npz": _save_npz}[fmt]
    mode = "w" if output else "x"
    for call_id, call_data in data.items():
        destination = destinations[call_id]
        try:
            save(destination, call_data, mode)
        except OSError as exc:
            if not output and isinstance(exc, FileExistsError):
                raise _existing_default_output(destination) from exc
            raise click.ClickException(
                f"Could not write extracted data to '{destination}' ({exc.strerror}). "
                "Choose a different directory with --output."
            ) from exc

        if destination.name == f"{call_id}.{fmt}":
            click.echo(f"Extracted: {call_id}")
        else:
            click.echo(f"Extracted: {call_id} -> {destination.name}")

    click.echo(f"\nData saved to: {output_dir}")


def _filename_key(name: str) -> str:
    """Compare names consistently on case- and normalization-insensitive disks."""
    return normalize("NFC", name).casefold()


def _export_destinations(
    call_ids: Collection[str], output_dir: Path, fmt: str
) -> dict[str, Path]:
    reserved = {
        _filename_key(call_id)
        for call_id in call_ids
        if call_id.translate(_FILENAME_TRANSLATION) == call_id
    }
    used: set[str] = set()
    destinations = {}
    for call_id in call_ids:
        base = call_id.translate(_FILENAME_TRANSLATION)
        stem = base
        key = _filename_key(stem)
        if key in used or (base != call_id and key in reserved):
            index = 2
            stem = f"{base}-{index}"
            while _filename_key(stem) in reserved:
                index += 1
                stem = f"{base}-{index}"
            key = _filename_key(stem)
        reserved.add(key)
        used.add(key)
        destinations[call_id] = output_dir / f"{stem}.{fmt}"
    return destinations


def _existing_default_output(path: Path) -> click.ClickException:
    return click.ClickException(
        f"Default export path '{path}' already exists. "
        "Choose a different directory with --output."
    )


def _file_identity(path: Path) -> tuple[int, int] | None:
    """Identify an existing file even when reached through another link."""
    try:
        stat = path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return None
    return stat.st_dev, stat.st_ino


def _save_json(path: Path, data: dict, mode: str) -> None:
    """Save data as JSON."""
    from .._serializer._utils import _convert_numpy_types

    encoded = json.dumps(_convert_numpy_types(data), indent=2)
    with path.open(mode, encoding="utf-8") as stream:
        stream.write(encoded)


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


def _save_npz(path: Path, data: dict, mode: str) -> None:
    """Save data as NPZ."""
    import numpy as np

    fields = _export_fields(data)
    with path.open(f"{mode}b") as stream:
        np.savez(stream, **fields)


def _save_csv(path: Path, data: dict, mode: str) -> None:
    """Save data as CSV."""
    import numpy as np

    from .._serializer._utils import claim_data_name

    fields = _export_fields(data)
    names = set(fields)
    coordinate_sizes = [
        np.size(fields[key]) for key in ("x", "y", "width", "height") if key in fields
    ]
    point_count = 0 if 0 in coordinate_sizes else max(coordinate_sizes, default=1)
    has_asymmetric_errors = False
    arrays = {}
    for name, value in fields.items():
        if not hasattr(value, "__len__") and not (name == "bins" and value is not None):
            continue
        array = np.asarray(value)
        if name in {"xerr", "yerr"} and array.ndim == 2 and array.shape[0] == 2:
            has_asymmetric_errors = True
            if array.shape[1] == 1:
                # Matplotlib broadcasts a single lower/upper pair to all points.
                array = np.broadcast_to(array, (2, point_count))
            for bound, values in zip(("lower", "upper"), array):
                key = claim_data_name(f"{name}_{bound}", names, "_")
                arrays[key] = values
        else:
            arrays[name] = array.ravel()

    if not arrays:
        return

    max_len = max(len(array) for array in arrays.values())
    if has_asymmetric_errors and point_count == 0:
        # A scalar bar extent with an empty position still plots zero bars.
        max_len = 0
    with path.open(mode, encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(arrays)
        for i in range(max_len):
            writer.writerow(
                str(array[i]) if i < len(array) else "" for array in arrays.values()
            )
