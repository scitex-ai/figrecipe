#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Subplots helper implementation for the public API."""

from typing import Any, Dict, Optional, Tuple, Union

from numpy.typing import NDArray

from .._utils._units import mm_to_inch
from .._wrappers import RecordingAxes, RecordingFigure


def _get_mm_value(explicit, global_style, style_path, default):
    """Get mm value with priority: explicit > global style > default."""
    if explicit is not None:
        return explicit
    if global_style is not None:
        try:
            val = global_style
            for key in style_path:
                val = val.get(key) if isinstance(val, dict) else getattr(val, key, None)
                if val is None:
                    break
            if val is not None:
                return val
        except (KeyError, AttributeError):
            pass
    return default


def _check_mm_layout(
    axes_width_mm,
    axes_height_mm,
    margin_left_mm,
    margin_right_mm,
    margin_bottom_mm,
    margin_top_mm,
    space_w_mm,
    space_h_mm,
    global_style,
):
    """Check if mm-based layout is requested."""
    has_explicit_mm = any(
        [
            axes_width_mm is not None,
            axes_height_mm is not None,
            margin_left_mm is not None,
            margin_right_mm is not None,
            margin_bottom_mm is not None,
            margin_top_mm is not None,
            space_w_mm is not None,
            space_h_mm is not None,
        ]
    )

    has_style_mm = False
    if global_style is not None:
        try:
            has_style_mm = (
                global_style.get("axes", {}).get("width_mm") is not None
                or getattr(getattr(global_style, "axes", None), "width_mm", None)
                is not None
            )
        except (KeyError, AttributeError):
            pass

    return has_explicit_mm or has_style_mm


def _warn_mm_layout_discarded(mm_layout, explicitly_requested: bool) -> None:
    """Say out loud that a computed mm layout is about to be thrown away.

    ``constrained_layout`` and mm positioning cannot both win: the mm path
    computes exact ``subplots_adjust`` fractions, and constrained_layout
    recomputes axes positions from decoration extents, overwriting them. The
    caller is not told, and the FIGURE still comes out the right overall size
    (it was sized from the same mm numbers) -- so the only visible symptom is
    that the AXES is bigger than asked for. Measured 2026-08-09: a 60mm axes
    renders at 82.57mm.

    Silence here is the failure. A caller who passes axes_width_mm=60 and
    receives 82.57mm has no way to discover why, and nothing in the output
    looks wrong. See the card
    figrecipe-rendered-axes-exceeds-requested-mm-by-a-constant-20260809 for the
    root cause.

    Since the mm-wins fix, an explicit mm request turns a STYLE-level
    constrained_layout off, so this fires only when the caller passed
    ``constrained_layout=True`` together with mm geometry.

    Only warns when the mm values were asked for EXPLICITLY. Style-supplied
    defaults would fire on every figure, and a warning that is always on is
    noise nobody reads.
    """
    if not explicitly_requested:
        return

    import warnings

    aw = mm_layout.get("axes_width_mm")
    ah = mm_layout.get("axes_height_mm")
    warnings.warn(
        f"figrecipe: mm layout was computed ({aw}x{ah}mm per axes) but "
        "DISCARDED because constrained_layout is active -- the rendered axes "
        "will be LARGER than requested. The figure's overall size is still "
        "correct, so this is not visible in the output. Omit "
        "constrained_layout (or pass constrained_layout=False) to get the mm "
        "sizing you asked for, or drop "
        "the axes_*_mm/margin_*_mm arguments to accept automatic layout.",
        UserWarning,
        stacklevel=3,
    )


def _warn_mm_request_ignored(asked: Dict[str, Any], figsize_given: bool) -> None:
    """Say that no mm layout is made although the caller asked for a size."""
    asked = {name: value for name, value in asked.items() if value is not None}
    if not asked:
        return

    import warnings

    named = ", ".join(f"{name}={value}" for name, value in asked.items())
    reason = (
        "figsize is given too, and it wins. Leave figsize out to get the mm size."
        if figsize_given
        else "the loaded style (MATPLOTLIB, for example) has no mm layout. "
        'Call fr.load_style("SCITEX") first to get the mm size.'
    )
    warnings.warn(
        f"figrecipe: {named} IGNORED: {reason}",
        UserWarning,
        stacklevel=4,
    )


def _calculate_mm_layout(
    nrows: int,
    ncols: int,
    axes_width_mm: Optional[float],
    axes_height_mm: Optional[float],
    margin_left_mm: Optional[float],
    margin_right_mm: Optional[float],
    margin_bottom_mm: Optional[float],
    margin_top_mm: Optional[float],
    space_w_mm: Optional[float],
    space_h_mm: Optional[float],
    global_style,
    kwargs: Dict[str, Any],
) -> Tuple[Optional[Dict[str, float]], Dict[str, Any]]:
    """Calculate mm-based layout and update kwargs with figsize.

    The margin_*_mm values are stored as CROP margins (final output margins
    after cropping). Internal padding uses large fixed values to accommodate
    labels, which will be cropped away.
    """
    aw = _get_mm_value(axes_width_mm, global_style, ["axes", "width_mm"], 40)
    ah = _get_mm_value(axes_height_mm, global_style, ["axes", "height_mm"], 28)
    sw = _get_mm_value(space_w_mm, global_style, ["spacing", "horizontal_mm"], 8)
    sh = _get_mm_value(space_h_mm, global_style, ["spacing", "vertical_mm"], 10)

    # User-specified margins are for CROPPING (final output margins)
    crop_ml = _get_mm_value(margin_left_mm, global_style, ["margins", "left_mm"], 1)
    crop_mr = _get_mm_value(margin_right_mm, global_style, ["margins", "right_mm"], 1)
    crop_mb = _get_mm_value(margin_bottom_mm, global_style, ["margins", "bottom_mm"], 1)
    crop_mt = _get_mm_value(margin_top_mm, global_style, ["margins", "top_mm"], 1)

    # Internal padding: large fixed values for label space (will be cropped)
    internal_ml = 20  # Space for y-axis label
    internal_mr = 10  # Space for right side
    internal_mb = 15  # Space for x-axis label
    internal_mt = 12  # Space for title

    # Calculate total figure size using INTERNAL padding
    total_width_mm = internal_ml + (ncols * aw) + ((ncols - 1) * sw) + internal_mr
    total_height_mm = internal_mb + (nrows * ah) + ((nrows - 1) * sh) + internal_mt

    # Convert to inches and set figsize
    kwargs["figsize"] = (mm_to_inch(total_width_mm), mm_to_inch(total_height_mm))

    mm_layout = {
        "axes_width_mm": aw,
        "axes_height_mm": ah,
        # Internal margins for figure layout
        "margin_left_mm": internal_ml,
        "margin_right_mm": internal_mr,
        "margin_bottom_mm": internal_mb,
        "margin_top_mm": internal_mt,
        "space_w_mm": sw,
        "space_h_mm": sh,
        # Crop margins for final output (stored separately)
        "crop_margin_left_mm": crop_ml,
        "crop_margin_right_mm": crop_mr,
        "crop_margin_bottom_mm": crop_mb,
        "crop_margin_top_mm": crop_mt,
    }

    return mm_layout, kwargs


def _apply_mm_layout_to_figure(
    fig: RecordingFigure,
    mm_layout: Dict[str, float],
    nrows: int,
    ncols: int,
):
    """Apply mm-based layout adjustments to figure."""
    ml = mm_layout["margin_left_mm"]
    mr = mm_layout["margin_right_mm"]
    mb = mm_layout["margin_bottom_mm"]
    mt = mm_layout["margin_top_mm"]
    aw = mm_layout["axes_width_mm"]
    ah = mm_layout["axes_height_mm"]
    sw = mm_layout["space_w_mm"]
    sh = mm_layout["space_h_mm"]

    total_width_mm = ml + (ncols * aw) + ((ncols - 1) * sw) + mr
    total_height_mm = mb + (nrows * ah) + ((nrows - 1) * sh) + mt

    # Calculate relative positions (0-1 range)
    left = ml / total_width_mm
    right = 1 - (mr / total_width_mm)
    bottom = mb / total_height_mm
    top = 1 - (mt / total_height_mm)

    # Calculate spacing as fraction of figure size
    wspace = sw / aw if ncols > 1 else 0
    hspace = sh / ah if nrows > 1 else 0

    fig.fig.subplots_adjust(
        left=left,
        right=right,
        bottom=bottom,
        top=top,
        wspace=wspace,
        hspace=hspace,
    )

    # Record layout in figure record for reproduction
    fig.record.layout = {
        "left": left,
        "right": right,
        "bottom": bottom,
        "top": top,
        "wspace": wspace,
        "hspace": hspace,
    }


def _apply_style_to_axes(
    fig: RecordingFigure,
    axes: Union[RecordingAxes, NDArray],
    nrows: int,
    ncols: int,
    style: Optional[Dict[str, Any]],
    apply_style_mm: bool,
    global_style,
) -> Optional[Dict[str, Any]]:
    """Apply style to axes and return style dict if applied."""
    import numpy as np

    from ..styles._internal import apply_style_mm as _apply_style
    from ..styles._internal import to_subplots_kwargs

    style_dict = None
    should_apply_style = False

    if style is not None:
        should_apply_style = True
        if hasattr(style, "to_subplots_kwargs"):
            # A style OBJECT is already complete -- it carries every key.
            style_dict = style.to_subplots_kwargs()
        else:
            # A DICT is an OVERRIDE, not a replacement. Taking it whole meant
            # every key the caller did not pass fell through to the literal
            # defaults inside apply_style_mm, which are NOT the loaded style's
            # values -- so a partial dict produced a third configuration that
            # was neither the style nor matplotlib. Measured 2026-09-02 in real
            # work: style={"font_family": ...} silently moved axes.labelsize
            # from 7.0 to 8.0, and style={} reverted the spines as well.
            # Callers were working around it with {**fr.SCITEX_STYLE, ...};
            # that is what this does, so nobody has to know to do it.
            from ..styles._style_keys import sync_size_aliases

            base = to_subplots_kwargs(global_style) if global_style is not None else {}
            style_dict = {**(base or {}), **sync_size_aliases(style)}
            # A key in NEITHER the resolved style NOR SCITEX_STYLE is honored by
            # no consumer, and the merge above carries it silently — which is how
            # a typo ("font_famly") becomes a no-op instead of a message. The
            # union is the vocabulary a caller may legitimately pass, computed
            # from what is already here rather than from a hand-kept list (card
            # figrecipe-three-style-key-vocabularies-disagree-20260907).
            from ..presets._scitex_style import SCITEX_STYLE
            from ..styles._style_keys import warn_unknown_style_keys

            warn_unknown_style_keys(style, set(base or {}) | set(SCITEX_STYLE))
    elif apply_style_mm and global_style is not None:
        style_dict = to_subplots_kwargs(global_style)
        if style_dict and style_dict.get("axes_thickness_mm") is not None:
            should_apply_style = True

    if should_apply_style and style_dict:
        if nrows == 1 and ncols == 1:
            _apply_style(axes._ax, style_dict)
        else:
            axes_array = np.array(axes)
            for ax in axes_array.flat:
                _apply_style(ax._ax if hasattr(ax, "_ax") else ax, style_dict)

        fig.record.style = style_dict

    return style_dict


def create_subplots(
    nrows: int = 1,
    ncols: int = 1,
    axes_width_mm: Optional[float] = None,
    axes_height_mm: Optional[float] = None,
    margin_left_mm: Optional[float] = None,
    margin_right_mm: Optional[float] = None,
    margin_bottom_mm: Optional[float] = None,
    margin_top_mm: Optional[float] = None,
    space_w_mm: Optional[float] = None,
    space_h_mm: Optional[float] = None,
    style: Optional[Dict[str, Any]] = None,
    apply_style_mm: bool = True,
    panel_labels: Optional[bool] = None,
    caption: Optional[str] = None,
    **kwargs,
) -> Tuple[RecordingFigure, Union[RecordingAxes, NDArray]]:
    """Core subplots implementation."""
    from .._wrappers._figure import create_recording_subplots
    from ..styles._style_loader import get_style, to_subplots_kwargs

    # Use get_style() to ensure style is loaded (triggers auto-load if needed)
    global_style = get_style()

    # Check if mm-based layout should be used
    # Skip mm layout if:
    # 1. figsize is explicitly provided, OR
    # 2. style has null width_mm/height_mm (e.g., MATPLOTLIB style)
    use_mm_layout = "figsize" not in kwargs
    if use_mm_layout and global_style is not None:
        # Check if style defines mm dimensions
        style_width = None
        style_height = None
        try:
            if hasattr(global_style, "axes"):
                style_width = getattr(global_style.axes, "width_mm", None)
                style_height = getattr(global_style.axes, "height_mm", None)
        except (KeyError, AttributeError):
            pass
        # If style explicitly sets null dimensions, don't use mm layout
        if style_width is None and style_height is None:
            use_mm_layout = False

    if use_mm_layout:
        mm_layout, kwargs = _calculate_mm_layout(
            nrows,
            ncols,
            axes_width_mm,
            axes_height_mm,
            margin_left_mm,
            margin_right_mm,
            margin_bottom_mm,
            margin_top_mm,
            space_w_mm,
            space_h_mm,
            global_style,
            kwargs,
        )
    else:
        mm_layout = None
        _warn_mm_request_ignored(
            {
                "axes_width_mm": axes_width_mm,
                "axes_height_mm": axes_height_mm,
                "margin_left_mm": margin_left_mm,
                "margin_right_mm": margin_right_mm,
                "margin_bottom_mm": margin_bottom_mm,
                "margin_top_mm": margin_top_mm,
                "space_w_mm": space_w_mm,
                "space_h_mm": space_h_mm,
            },
            figsize_given="figsize" in kwargs,
        )

    # Apply DPI from global style if not explicitly provided.
    # Prefer output.display_dpi (inline notebook backend) over output.dpi
    # (savefig); this keeps publication-grade saved files while making
    # inline previews ~9x lighter for the typical (figsize, ipynb) case.
    if "dpi" not in kwargs and global_style is not None:
        style_dpi = None
        try:
            if hasattr(global_style, "figure") and hasattr(global_style.figure, "dpi"):
                style_dpi = global_style.figure.dpi
            elif hasattr(global_style, "output"):
                # Try display_dpi first, then dpi (back-compat).
                if hasattr(global_style.output, "display_dpi"):
                    style_dpi = global_style.output.display_dpi
                elif hasattr(global_style.output, "dpi"):
                    style_dpi = global_style.output.dpi
        except (KeyError, AttributeError):
            pass
        if style_dpi is not None:
            kwargs["dpi"] = style_dpi

    # Handle style parameter
    if style is not None:
        if hasattr(style, "to_subplots_kwargs"):
            style_kwargs = style.to_subplots_kwargs()
            for key, value in style_kwargs.items():
                if key not in kwargs:
                    kwargs[key] = value

    # Check if style specifies constrained_layout
    style_constrained = False
    if global_style is not None:
        style_dict_check = to_subplots_kwargs(global_style)
        style_constrained = style_dict_check.get("constrained_layout", False)

    # An EXPLICIT mm request is a contract: the axes must render at the size
    # asked for. constrained_layout re-solves axes positions from decoration
    # extents and would discard it (60 mm requested -> 82.57 mm rendered), so a
    # style-level constrained_layout only applies when the caller asked for no
    # mm geometry. A caller who passes constrained_layout=True explicitly keeps
    # it and is warned below that the mm request is discarded.
    explicit_mm = any(
        v is not None
        for v in (
            axes_width_mm,
            axes_height_mm,
            margin_left_mm,
            margin_right_mm,
            margin_bottom_mm,
            margin_top_mm,
            space_w_mm,
            space_h_mm,
        )
    )
    if "constrained_layout" not in kwargs:
        kwargs["constrained_layout"] = (
            False if (explicit_mm and mm_layout is not None) else style_constrained
        )

    # Create the recording subplots
    fig, axes = create_recording_subplots(nrows, ncols, **kwargs)

    # Record constrained_layout setting for reproduction
    fig.record.constrained_layout = kwargs.get("constrained_layout", False)

    # Store mm_layout metadata on figure for serialization and auto-crop
    # Always store _mm_layout so auto-crop works, but only apply layout
    # adjustments when not using constrained_layout (they conflict)
    use_constrained = kwargs.get("constrained_layout", False)
    if mm_layout is not None:
        fig._mm_layout = mm_layout
        if not use_constrained:
            _apply_mm_layout_to_figure(fig, mm_layout, nrows, ncols)
        else:
            _warn_mm_layout_discarded(mm_layout, explicitly_requested=explicit_mm)

    # Apply styling using helper
    _apply_style_to_axes(fig, axes, nrows, ncols, style, apply_style_mm, global_style)

    # Determine panel_labels setting
    use_panel_labels = panel_labels
    if use_panel_labels is None and global_style is not None:
        behavior = global_style.get("behavior", {})
        use_panel_labels = behavior.get("panel_labels", False)

    # Add panel labels if enabled (for multi-panel figures)
    if use_panel_labels and (nrows > 1 or ncols > 1):
        fig.add_panel_labels()

    # Render caption if provided
    if caption is not None:
        fig.record.caption = caption
        from .._captions._public import add_figure_caption

        add_figure_caption(fig, caption, position="bottom")

    return fig, axes


__all__ = [
    "_get_mm_value",
    "_check_mm_layout",
    "_calculate_mm_layout",
    "_apply_mm_layout_to_figure",
    "_apply_style_to_axes",
    "create_subplots",
]

# EOF
