#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Caption/acknowledgement credit text derived from recorded icon assets.

A licence such as CC BY 4.0 asks for a credit where the figure is published.
The credit belongs in the caption or acknowledgements, not inside the
artwork, so it is derived from what the recipe recorded: every
``icon_assets`` entry carries the pack, version, icon, SHA-256 and licence.
"""

from pathlib import Path
from typing import Any, Mapping, Union

from ._icon_packs import credits_text, find_icon_assets


def icon_credits(source: Union["Any", Mapping, str, Path]) -> str:
    """Return the credit sentence(s) for the icon packs a figure uses.

    Parameters
    ----------
    source : Diagram, dict or path
        A ``Diagram``, a recipe dict, or a saved recipe ``.yaml`` (a standalone
        diagram recipe or a figure recipe that embeds diagrams).

    Returns
    -------
    str
        One sentence per pack, e.g. ``"Icons: Font Awesome Free 6.7.2 by
        Fonticons, Inc. (https://fontawesome.com), licensed under CC BY 4.0
        (...)."``; empty when no pack icon is used. Append it to the caption,
        e.g. ``fr.compose(..., caption=f"Overview. {icon_credits(recipe)}")``.
    """
    if isinstance(source, (str, Path)):
        import yaml

        with open(source, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    elif isinstance(source, Mapping):
        data = source
    elif hasattr(source, "to_dict"):
        data = source.to_dict()
    else:
        raise TypeError(
            f"icon_credits() needs a Diagram, recipe dict or path, got {type(source)!r}"
        )
    return credits_text(find_icon_assets(data))


__all__ = ["icon_credits"]

# EOF
