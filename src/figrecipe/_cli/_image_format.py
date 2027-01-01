"""Shared image format option for figure-export commands."""

from typing import Optional

import click

_FORMAT_ALIASES = {"jpg": "jpeg", "tif": "tiff"}


def _image_format_choices() -> click.Choice:
    from .._api._save_config import IMAGE_EXTENSIONS

    return click.Choice(sorted(extension[1:] for extension in IMAGE_EXTENSIONS))


def _validate_format(ctx, param, value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return _image_format_choices().convert(value, param, ctx)


def _complete_format(ctx, param, incomplete):
    return _image_format_choices().shell_complete(ctx, param, incomplete)


def check_output_format(suffix: str, fmt: Optional[str]) -> None:
    """Reject a filename extension for a different image format."""
    if fmt is None:
        return
    extension = suffix.removeprefix(".")
    extension_format = _FORMAT_ALIASES.get(extension, extension)
    requested_format = _FORMAT_ALIASES.get(fmt, fmt)
    if extension_format != requested_format:
        raise click.UsageError(
            f"Output extension {suffix!r} does not match --format {fmt}."
        )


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
