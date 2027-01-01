"""Shared image format option for figure-export commands."""

from typing import Optional

import click


def _image_format_choices() -> click.Choice:
    from .._api._save_config import IMAGE_EXTENSIONS

    return click.Choice(sorted(extension[1:] for extension in IMAGE_EXTENSIONS))


def _validate_format(ctx, param, value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return _image_format_choices().convert(value, param, ctx)


def _complete_format(ctx, param, incomplete):
    return _image_format_choices().shell_complete(ctx, param, incomplete)


image_format_option = click.option(
    "-f",
    "--format",
    "fmt",
    callback=_validate_format,
    shell_complete=_complete_format,
    help="Output format: eps, jpeg, jpg, pdf, png, svg, tif, or tiff. "
    "Inferred from the output extension, or PNG by default. "
    "With no --output, use this format in the default filename.",
)
