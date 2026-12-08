#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Icon methods of Diagram (free-standing icons, credits, project-local copies)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from ._specs import IconSpec, PositionSpec


class DiagramIconsMixin:
    """add_icon / icon_credits / localize_icons, mixed into Diagram."""

    def add_icon(
        self,
        id: str,
        source: str,
        x_mm: float,
        y_mm: float,
        width_mm: float = 8.0,
        height_mm: float = 8.0,
        color: Optional[str] = None,
        opacity: float = 1.0,
    ):
        """Add a built-in icon, local image, or registered pack@version:name.

        Coordinates are stored as plain floats (a numpy scalar would leak into
        the YAML recipe as a Python-object tag that ``yaml.safe_load`` rejects).
        For an icon inside a box, prefer ``add_box(..., icon=...)``.
        """
        self._icons[id] = IconSpec(
            id=id, source=source, color=color, opacity=float(opacity)
        )
        self._positions[id] = PositionSpec(
            float(x_mm), float(y_mm), float(width_mm), float(height_mm)
        )
        return self

    def icon_credits(self) -> str:
        """Caption/acknowledgement text crediting the icon packs used here.

        Empty when no registered pack icon is used. CC BY packs such as Font
        Awesome Free require this credit wherever the figure is published.
        """
        from ._icon_credits import icon_credits

        return icon_credits(self)

    def localize_icons(self, folder: Union[str, Path]) -> list:
        """Copy each pack icon's file into ``folder`` and draw it from there.

        A pack cache lives outside the project, so a provenance bundle cannot
        carry it. After this call the icons are read from ``folder`` (inside
        the project), recorded as inputs from there, and listed in the recipe
        as ``icon_assets[].file``. ``Diagram.save`` does this automatically
        into ``<figure>_icons/``; call it yourself before ``ax.diagram(d)``.
        Returns the local paths.
        """
        from ._icon_local import localize_icons

        return localize_icons(self, Path(folder))


__all__ = ["DiagramIconsMixin"]

# EOF
