#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Single-plot bundle (.plt.zip) - thin wrapper over figrecipe bundle functions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional, Tuple, Union

from .._host._project_files import make_folder, named_path
from .._host._zip import read_members, read_zip, write_members, write_zip

__all__ = ["Pltz"]


def _preview_background(spec: dict) -> dict:
    """Read only supported background values from a saved bundle spec."""
    background = spec.get("export_background")
    if not isinstance(background, dict):
        return {}

    result = {}
    transparent = background.get("transparent")
    if isinstance(transparent, bool):
        result["transparent"] = transparent
    facecolor = background.get("facecolor")
    if facecolor in ("auto", "none") or (
        isinstance(facecolor, list)
        and len(facecolor) == 4
        and all(
            type(channel) in (int, float) and 0 <= channel <= 1 for channel in facecolor
        )
    ):
        result["facecolor"] = facecolor
    return result


class Pltz:
    """Single-plot bundle (.plt.zip).

    Thin wrapper around figrecipe's existing bundle functions:
    - load_bundle()
    - save_bundle()
    - reproduce_bundle()

    Bundle structure (inside ZIP)::

        {stem}/
            spec.json    # WHAT to plot (semantic specification)
            style.json   # HOW it looks (appearance settings)
            data.csv     # Raw data
            recipe.yaml  # Reproducible recipe
            exports/
                figure.png
    """

    def __init__(self, path: Union[str, Path]):
        from ._load import load_bundle

        self.path = named_path(path)
        self.spec, self.style, self.data = load_bundle(self.path)

    @classmethod
    def from_png(
        cls,
        png_bytes: bytes,
        path: Union[str, Path],
        plot_type: str = "image",
        spec: Optional[dict] = None,
        style: Optional[dict] = None,
        hitmap_bytes: Optional[bytes] = None,
        hitmap_color_map: Optional[dict] = None,
        data_csv: Optional[str] = None,
    ) -> "Pltz":
        """Create a .plt.zip bundle wrapping a pre-rendered PNG image.

        Useful when a figure is rendered externally (e.g., from a gallery
        template) and needs to be stored as a figrecipe bundle.

        Parameters
        ----------
        png_bytes : bytes
            PNG image data.
        path : str or Path
            Output path for the .plt.zip file.
        plot_type : str, optional
            Plot type label stored in spec.json (default: "image").
        spec : dict, optional
            Additional spec entries (default: {}).
        style : dict, optional
            Style entries (default: {}).

        Returns
        -------
        Pltz
            Loaded Pltz instance wrapping the saved bundle.
        """
        path = Path(path)
        make_folder(path.parent)

        bundle_spec = {"plot_type": plot_type}
        if spec:
            bundle_spec.update(spec)

        with write_zip(path) as zf:
            zf.writestr(
                "manifest.json",
                json.dumps({"bundle_type": "PLTZ", "version": "1.0"}, indent=2),
            )
            zf.writestr(
                "spec.json",
                json.dumps(bundle_spec, indent=2),
            )
            zf.writestr(
                "style.json",
                json.dumps(style or {}, indent=2),
            )
            zf.writestr("exports/figure.png", png_bytes)
            if hitmap_bytes:
                zf.writestr("exports/hitmap.png", hitmap_bytes)
            if hitmap_color_map:
                zf.writestr(
                    "metadata/hitmap_color_map.json",
                    json.dumps(hitmap_color_map, indent=2),
                )
            if data_csv:
                zf.writestr("data.csv", data_csv)

        return cls(path)

    @classmethod
    def create(
        cls, path: Union[str, Path], fig, *, dpi: Optional[int] = None, facecolor=None
    ) -> "Pltz":
        """Save a RecordingFigure as a .plt.zip bundle.

        Parameters
        ----------
        path : str or Path
            Output path. If it doesn't end in .zip, .zip is appended.
        fig : RecordingFigure
            Figure created with figrecipe.subplots().
        dpi : int, optional
            Resolution for the bundled export.
        facecolor : Matplotlib color, optional
            Background color for the export and regenerated previews.

        Returns
        -------
        Pltz
            Loaded Pltz instance wrapping the saved bundle.
        """
        from ._save import save_bundle

        actual_path = save_bundle(fig, path, dpi=dpi, facecolor=facecolor)
        return cls(actual_path)

    def get_preview(self) -> Optional[bytes]:
        """Read pre-rendered preview PNG from bundle.

        Returns
        -------
        bytes or None
            PNG bytes, or None if no preview image is stored.
        """
        try:
            with read_zip(self.path) as zf:
                for name in zf.namelist():
                    if name.endswith(".png") and "hitmap" not in name:
                        return zf.read(name)
        except Exception:
            pass
        return None

    def render_preview(self) -> Optional[bytes]:
        """Reproduce figure and render to PNG bytes.

        Returns
        -------
        bytes or None
            PNG bytes, or None on failure.
        """
        import io
        import os

        os.environ["MPLBACKEND"] = "Agg"
        try:
            import matplotlib

            matplotlib.use("Agg")
            from ._load import reproduce_bundle
            from ._save import _save_export

            fig, _ = reproduce_bundle(self.path)
            buf = io.BytesIO()
            _save_export(
                fig,
                buf,
                format="png",
                dpi=150,
                **_preview_background(self.spec),
            )
            buf.seek(0)
            return buf.read()
        except Exception:
            return None

    def save(self) -> None:
        """Save spec/style changes back to bundle in-place.

        Updates spec.json and style.json inside the ZIP without
        re-rendering the figure.
        """
        # Read all current entries
        entries = read_members(self.path)

        # Detect prefix used inside ZIP (figrecipe uses {stem}/ as root dir)
        root_dir = self.path.stem
        # Double extension: "panelA.plt.zip" → stem "panelA.plt"
        if root_dir.endswith(".plt"):
            root_dir = root_dir[:-4]

        spec_key = (
            f"{root_dir}/spec.json"
            if f"{root_dir}/spec.json" in entries
            else "spec.json"
        )
        style_key = (
            f"{root_dir}/style.json"
            if f"{root_dir}/style.json" in entries
            else "style.json"
        )

        entries[spec_key] = json.dumps(self.spec, indent=2, default=str).encode()
        entries[style_key] = json.dumps(self.style, indent=2, default=str).encode()

        # Rebuild ZIP atomically via temp file
        write_members(self.path, entries)

    def update_preview(self) -> None:
        """Re-render and update preview PNG in bundle."""
        preview = self.render_preview()
        if not preview:
            return

        entries = read_members(self.path)

        # Find existing PNG (not hitmap)
        png_key = next(
            (n for n in entries if n.endswith(".png") and "hitmap" not in n),
            None,
        )
        if png_key is None:
            root_dir = self.path.stem
            if root_dir.endswith(".plt"):
                root_dir = root_dir[:-4]
            png_key = f"{root_dir}/exports/figure.png"

        entries[png_key] = preview

        write_members(self.path, entries)

    def reproduce(self) -> Tuple[Any, Any]:
        """Reproduce figure from bundle.

        Returns
        -------
        tuple
            (fig, axes) reproduced from bundle.
        """
        from ._load import reproduce_bundle

        return reproduce_bundle(self.path)


# EOF
