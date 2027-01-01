#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bundle and path resolution utilities for figrecipe.

This module provides utilities for resolving recipe paths from:
- Direct YAML files (.yaml, .yml)
- Image files (.png, .jpg, etc.) with associated YAML
- Bundle directories containing recipe.yaml
- ZIP files containing recipe.yaml

This enables integration with FTS (Figure Transfer Specification) bundles.
"""

import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path
from typing import Optional, Tuple, Union

from .._host._hosting import is_hosted
from .._host._project_files import (
    in_project,
    named_path,
    open_named,
    recipe_files,
    scratch_folder,
)
from .._host._zip import read_zip

# Standard recipe filename in bundles
RECIPE_FILENAME = "recipe.yaml"
RECIPE_FILENAME_ALT = "recipe.yml"

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".pdf", ".eps", ".svg", ".tif", ".tiff"}


@contextmanager
def bundle_recipe_source(path: Path):
    """Keep the resolved recipe and its backing data available while in use."""
    if path.is_dir() or path.suffix.lower() in _IMAGE_SUFFIXES:
        if is_hosted() and not in_project():
            path = path.absolute()
        with recipe_files(path):
            recipe_path, _ = resolve_recipe_path(path)
            yield recipe_path
    elif path.suffix.lower() == ".zip":
        with recipe_files(path), scratch_folder("figrecipe_bundle_") as unpacked:
            recipe_path, _ = resolve_recipe_path(path, unpacked)
            yield recipe_path
    else:
        yield path


def resolve_recipe_path(
    path: Union[str, Path],
    extract_dir: Optional[Path] = None,
) -> Tuple[Path, Optional[Path]]:
    """Resolve a path to a recipe YAML file.

    Handles multiple input formats:
    - Direct YAML file: Returns as-is
    - Image file (.png, etc.): Finds associated .yaml or .yml
    - Directory: Looks for recipe.yaml inside
    - ZIP file: Extracts and finds recipe.yaml

    Parameters
    ----------
    path : str or Path
        Input path - can be YAML, image, directory, or ZIP.
    extract_dir : Path, optional
        Directory to extract ZIP contents to. If None, uses a temp directory.

    Returns
    -------
    tuple
        (recipe_path, temp_dir) where temp_dir is set if extraction occurred
        and the caller should clean it up, or None if no cleanup needed.

    Raises
    ------
    FileNotFoundError
        If path doesn't exist or recipe.yaml not found.
    ValueError
        If path type is not supported.

    Examples
    --------
    >>> recipe_path, temp = resolve_recipe_path("figure.yaml")
    >>> recipe_path, temp = resolve_recipe_path("figure/")
    >>> recipe_path, temp = resolve_recipe_path("figure.zip")
    """
    path = named_path(path)

    if not path.exists():
        raise FileNotFoundError(f"Path not found: {path}")

    if path.is_dir():
        return _resolve_from_directory(path), None

    # Direct YAML file
    if path.suffix.lower() in (".yaml", ".yml"):
        return path, None

    # Image file - find associated YAML
    if path.suffix.lower() in _IMAGE_SUFFIXES:
        return _resolve_from_image(path), None

    # ZIP file - extract and find recipe.yaml
    if path.suffix.lower() == ".zip":
        return _resolve_from_zip(path, extract_dir)

    raise ValueError(
        f"Unsupported path type: {path.suffix}. "
        f"Expected .yaml, .yml, .png, .zip, or directory."
    )


def find_companion_recipe(image_path: Path) -> Optional[Path]:
    """Find a same-stem recipe for an image, preferring .yaml over .yml."""
    for suffix in (".yaml", ".yml"):
        candidate = image_path.with_suffix(suffix)
        if candidate.is_file():
            return candidate
    return None


def _resolve_from_image(path: Path) -> Path:
    """Find the YAML recipe associated with an image or explain what's missing."""
    recipe = find_companion_recipe(path)
    if recipe is not None:
        return recipe
    raise FileNotFoundError(
        f"Recipe file not found for {path.name}. "
        f"Expected {path.with_suffix('.yaml').name} or {path.with_suffix('.yml').name}"
    )


def _resolve_from_directory(path: Path) -> Path:
    """Find recipe.yaml inside a directory (FTS bundle)."""
    recipe_path = path / RECIPE_FILENAME
    if recipe_path.is_file():
        return recipe_path

    recipe_alt = path / RECIPE_FILENAME_ALT
    if recipe_alt.is_file():
        return recipe_alt

    # Also check for any .yaml file as fallback
    yaml_files = [
        candidate
        for pattern in ("*.yaml", "*.yml")
        for candidate in path.glob(pattern)
        if candidate.is_file()
    ]
    if len(yaml_files) == 1:
        return yaml_files[0]

    if yaml_files:
        raise FileNotFoundError(
            f"Multiple YAML files found in {path}. "
            f"Expected {RECIPE_FILENAME}, {RECIPE_FILENAME_ALT}, or a single YAML file. "
            "Pass the recipe file directly to choose one."
        )

    raise FileNotFoundError(
        f"No recipe found in directory {path}. "
        f"Expected {RECIPE_FILENAME}, {RECIPE_FILENAME_ALT}, or a single .yaml or .yml file."
    )


def _resolve_from_zip(
    path: Path,
    extract_dir: Optional[Path] = None,
) -> Tuple[Path, Path]:
    """Extract ZIP and find recipe.yaml inside."""
    with open_named(path) as stream:
        if not zipfile.is_zipfile(stream):
            raise ValueError(f"Not a valid ZIP file: {path}")

    # Create extraction directory
    if extract_dir is None:
        extract_dir = Path(tempfile.mkdtemp(prefix="figrecipe_bundle_"))

    with read_zip(path) as zf:
        # Find recipe.yaml in the ZIP
        recipe_name = None
        for name in zf.namelist():
            basename = Path(name).name
            if basename in (RECIPE_FILENAME, RECIPE_FILENAME_ALT):
                recipe_name = name
                break

        if recipe_name is None:
            # Try to find any yaml file
            yaml_files = [n for n in zf.namelist() if n.endswith((".yaml", ".yml"))]
            if len(yaml_files) == 1:
                recipe_name = yaml_files[0]
            elif yaml_files:
                raise FileNotFoundError(
                    f"Multiple YAML files found in {path}. Expected {RECIPE_FILENAME}."
                )
            else:
                raise FileNotFoundError(
                    f"No recipe found in ZIP {path}. Expected {RECIPE_FILENAME}."
                )

        # Extract all files (needed for data files referenced by recipe)
        zf.extractall(extract_dir)

    recipe_path = extract_dir / recipe_name
    return recipe_path, extract_dir


def is_bundle_path(path: Union[str, Path]) -> bool:
    """Check if path is a bundle directory or ZIP.

    Parameters
    ----------
    path : str or Path
        Path to check.

    Returns
    -------
    bool
        True if path is a directory or ZIP file.
    """
    path = Path(path)
    if not path.exists():
        return False
    return path.is_dir() or path.suffix.lower() == ".zip"


__all__ = [
    "resolve_recipe_path",
    "is_bundle_path",
    "RECIPE_FILENAME",
]
