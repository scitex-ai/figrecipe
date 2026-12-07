#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Post-render hooks of :meth:`Diagram.render`.

* :func:`record_render_call` — GH #139 recipe recording for ``render(ax)``.
* :func:`install_svg_autocrop` — crop any ``.svg`` written by ``fig.savefig``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

if TYPE_CHECKING:
    from ._core import Diagram

logger = slogging.getLogger(__name__)

__all__ = ["install_svg_autocrop", "record_render_call"]


def record_render_call(diagram: "Diagram", ax) -> None:
    """Record a render onto a figrecipe-recording axes as one "diagram" call.

    GH #139: the recipe's reproducer replays it via replay_diagram_native_call
    (wired to function="diagram" in _reproducer/_core.py via
    _replay_diagram.py). Without this hook, users who call
    ``Diagram.render(ax)`` directly on a figrecipe-recording axes get a
    recipe with NO record of the diagram render, so
    ``fr.save(fig, validate=True)`` round-trips into a blank panel and
    fails the MSE check (figrecipe-concept violation per #139). The
    ``ax.diagram(...)`` wrapper path already records via
    _wrappers/_axes_diagram::_record_diagram_call; this mirrors that
    for the direct-render path so the two entry points stay in sync.
    """
    if (
        ax is None
        or getattr(ax, "_recorder", None) is None
        or getattr(ax, "_position", None) is None
    ):
        return
    try:
        # NB: from figrecipe/_diagram/_diagram/, `..` is figrecipe._diagram
        # (NOT figrecipe). To reach figrecipe._wrappers we need a third dot.
        # v0.28.15/16/17 had `..` here and the recording silently swallowed
        # the ImportError, so `Diagram.render(ax)` looked fine but produced
        # ZERO recipe entries — exactly the symptom that surfaced in #139.
        from ..._wrappers._axes_diagram import _record_diagram_call

        _record_diagram_call(ax._recorder, ax._position, None, diagram)
    except ImportError as _e:
        # Make this LOUD, not silent — a silent ImportError here
        # turns the round-trip fix back into the original bug.
        logger.error(
            "Failed to import _record_diagram_call for GH #139 recording "
            "(diagram round-trip will silently regress): %s",
            _e,
        )
    except Exception as _e:  # noqa: BLE001 - defensive: never break render
        logger.warning(f"Failed to record diagram for recipe replay: {_e}")


def install_svg_autocrop(fig) -> None:
    """Auto-crop SVG on any savefig call (stx.io.save, direct, etc.).

    Pixel-analysis approach: renders temp PNG -> find_content_area -> adjust
    viewBox. The unpatched savefig stays reachable as
    ``fig._figrecipe_original_savefig`` (used by crop_svg and Diagram.to_svg).
    """
    _original_savefig = fig.savefig
    fig._figrecipe_original_savefig = _original_savefig

    def _savefig_with_svg_crop(fname, **kwargs):
        from pathlib import Path as _Path

        is_path = isinstance(fname, (str, _Path))
        if not (is_path and _Path(fname).suffix.lower() == ".svg"):
            return _original_savefig(fname, **kwargs)
        # Render into memory, crop the viewBox, write the file once: the
        # saved SVG is never read back (a read-back is a provenance input).
        from io import StringIO

        from figrecipe._utils._crop import crop_svg

        buf = StringIO()
        _original_savefig(buf, **{**kwargs, "format": "svg"})
        crop_svg(_Path(fname), fig, margin_mm=2.0, svg_text=buf.getvalue())
        return None

    fig.savefig = _savefig_with_svg_crop


# EOF
