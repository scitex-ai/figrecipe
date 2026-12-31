"""Vertical bar charts with SciTeX error bar styling."""

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from .._recorder import Recorder


def bar_plot(
    ax: "Axes",
    args: tuple,
    kwargs: dict,
    recorder: "Recorder",
    position: tuple,
    track: bool,
    call_id: Optional[str],
    artist_refs: Optional[dict] = None,
):
    """Bar chart with SCITEX error bar styling.

    ``artist_refs`` is the owning RecordingAxes' ``_artist_refs`` map. This
    method records OUTSIDE the generic funnel, so the BarContainer's patches
    must be noted for the save-time visibility annotation HERE, or a hidden
    ``ax.bar()`` replays drawn (card
    figrecipe-hidden-bar-imshow-not-registered-in-artist-funnel-20260927).
    """
    from .._utils._units import mm_to_pt
    from ..styles._internal import get_style, resolve_colors_in_kwargs
    from ._axes_helpers import inject_clip_on_from_style

    # Resolve named colors to style colors
    kwargs = resolve_colors_in_kwargs(kwargs)
    own_clip = "clip_on" in kwargs
    kwargs = inject_clip_on_from_style(kwargs, "bar")
    styled_clip = not own_clip and "clip_on" in kwargs

    # Extract stats before passing to matplotlib (it's metadata only)
    stats = kwargs.pop("stats", None)

    # Get style settings
    style = get_style()

    # Apply error bar styling if yerr or xerr is present
    if style and ("yerr" in kwargs or "xerr" in kwargs):
        lines_style = style.get("lines", {})
        errorbar_mm = lines_style.get("errorbar_mm", 0.12)
        errorbar_cap_mm = lines_style.get("errorbar_cap_mm", 0.8)

        # Convert mm to points
        elinewidth = mm_to_pt(errorbar_mm)
        capthick = mm_to_pt(errorbar_mm)
        capsize = mm_to_pt(errorbar_cap_mm)

        # Merge with existing error_kw if provided
        error_kw = kwargs.get("error_kw", {})
        if "elinewidth" not in error_kw:
            error_kw["elinewidth"] = elinewidth
        if "capthick" not in error_kw:
            error_kw["capthick"] = capthick
        kwargs["error_kw"] = error_kw

        # Set capsize if not already specified
        if "capsize" not in kwargs:
            kwargs["capsize"] = capsize

    # Call matplotlib's bar
    result = ax.bar(*args, **kwargs)

    # Record the call if tracking is enabled
    if track:
        from ._axes_helpers import (
            args_have_fmt_color,
            extract_color_from_result,
            snapshot_named_bar_data,
        )

        recorded_kwargs = kwargs.copy()
        snapshot_named_bar_data(args, recorded_kwargs)

        # Add stats back for recording (it's metadata)
        if stats is not None:
            recorded_kwargs["stats"] = stats

        # Capture color if not specified
        if (
            "color" not in recorded_kwargs
            and "c" not in recorded_kwargs
            and not args_have_fmt_color(args)
        ):
            actual_color = extract_color_from_result("bar", result)
            if actual_color is not None:
                recorded_kwargs["color"] = actual_color

        record = recorder.record_call(
            ax_position=position,
            method_name="bar",
            args=args,
            kwargs=recorded_kwargs,
            call_id=call_id,
        )
        # Note the BarContainer's patches for the save-time visibility
        # annotation; this record site bypasses the generic funnel.
        from .._recorder._artists import note_call_artists

        note_call_artists(artist_refs, "bar", record, result)

    if styled_clip:
        from ..styles._clipping import note_styled_clip

        note_styled_clip(ax, result, record if track else None)

    return result
