#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Clip a plot at the axes only when a limit cuts its data.

The SCITEX style draws with ``clip_on=False`` so that a line, a marker or a bar
edge lying exactly ON a limit keeps its full width instead of being cut in half.
That is only right while the data end inside the axes. With a limit that cuts
the data (``set_ylim(1.0, 1.15)`` on bars that start at 0) the marks would run
over the tick labels and stretch the saved image.

So the choice is made per call, once the limits are final: every call whose
``clip_on=False`` came from the style is remembered here, and
:func:`finalize_clipping` clips it if any of its marks reaches past the axes.
The decision goes into the call's record too, so a recipe replays it. A
``clip_on`` the caller wrote is never touched: drawing outside the axes on
purpose (scale bars, brackets) keeps working.
"""

from typing import Any, List

import numpy as np

#: How far past the axes counts as "cut", as a fraction of the axes size. Only
#: rounding is forgiven; line and marker widths are not part of the measurement.
_TOLERANCE = 1e-6


class _StyledCall:
    """The marks of one call whose ``clip_on=False`` came from the style."""

    def __init__(self, artists: List[Any], record: Any = None):
        self.artists = artists
        self.record = record


def note_styled_clip(ax: Any, result: Any, record: Any = None) -> None:
    """Remember one call's marks, so that the final limits decide on clipping."""
    from .._recorder._artists import flatten_artists

    artists = [a for a in flatten_artists(result) if hasattr(a, "get_clip_on")]
    if not artists and ax.lines:
        artists = [ax.lines[-1]]  # psd, csd and cohere return numbers only
    artists = [a for a in artists if not a.get_clip_on()]
    if artists:
        calls = getattr(ax, "_figrecipe_styled_clips", None)
        if calls is None:
            calls = ax._figrecipe_styled_clips = []
        calls.append(_StyledCall(artists, record))


def finalize_clipping(ax: Any) -> None:
    """Clip every remembered call that the current limits cut; unclip the rest."""
    calls = getattr(ax, "_figrecipe_styled_clips", None)
    if not calls or ax.name != "rectilinear":
        return
    ax.get_xlim(), ax.get_ylim()  # settles a pending autoscale
    for call in calls:
        live = [a for a in call.artists if a.axes is ax]
        cut = any(reaches_past_axes(a, ax) for a in live)
        for artist in live:
            artist.set_clip_on(cut)
        if call.record is not None and live:
            call.record.kwargs["clip_on"] = cut


def reaches_past_axes(artist: Any, ax: Any) -> bool:
    """True when the artist's data (not its line width) leave the axes."""
    if not artist.get_visible():
        return False
    points = _data_points(artist, ax)
    if points is None or len(points) == 0:
        return False
    with np.errstate(all="ignore"):
        at = ax.transAxes.inverted().transform(points)
    at = at[~np.isnan(at).any(axis=1)]
    return bool(((at < -_TOLERANCE) | (at > 1 + _TOLERANCE)).any())


def _vertices(path: Any) -> np.ndarray:
    """The path's points, without the placeholder matplotlib stores on closing."""
    if path.codes is None:
        return path.vertices
    return path.vertices[path.codes != path.CLOSEPOLY]


def _data_points(artist: Any, ax: Any):
    """Points of the artist in display coordinates, or None when it has none."""
    from matplotlib.collections import Collection, QuadMesh
    from matplotlib.image import AxesImage
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    with np.errstate(all="ignore"):
        if isinstance(artist, Line2D):
            return artist.get_transform().transform(artist.get_xydata())
        if isinstance(artist, Patch):
            return artist.get_transform().transform(_vertices(artist.get_path()))
        if isinstance(artist, AxesImage):
            left, right, bottom, top = artist.get_extent()
            corners = [(left, bottom), (right, top)]
            return artist.get_transform().transform(corners)
        if isinstance(artist, Collection):
            offsets = np.ma.filled(
                np.ma.asarray(artist.get_offsets(), dtype=float), np.nan
            )
            if artist.get_offset_transform().contains_branch(ax.transData):
                # Markers, arrows, hexagons: their centres are the data.
                return artist.get_offset_transform().transform(offsets)
            if isinstance(artist, QuadMesh):
                corners = np.ma.filled(artist.get_coordinates(), np.nan)
                return artist.get_transform().transform(corners.reshape(-1, 2))
            paths = [v for v in map(_vertices, artist.get_paths()) if len(v)]
            if paths:
                return artist.get_transform().transform(np.concatenate(paths))
    return None


__all__ = ["finalize_clipping", "note_styled_clip", "reaches_past_axes"]

# EOF
