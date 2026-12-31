#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render caption text for figrecipe compose figures.

Wires fr.compose(caption=..., panel_captions=...) into the
add_figure_caption / add_panel_captions public API.
"""

from typing import List, Optional, Union

import numpy as np

from .._wrappers import RecordingAxes, RecordingFigure
from ._panel_labels import _panel_extent


def _strip_markdown(text: str) -> str:
    return text.replace("**", "").replace("*", "")


def _flatten_axes(
    axes: Union[RecordingAxes, np.ndarray, List[RecordingAxes]],
) -> List[RecordingAxes]:
    """Flatten axes into 1D list."""
    if isinstance(axes, RecordingAxes):
        return [axes]
    if isinstance(axes, np.ndarray):
        return list(axes.flat)
    if isinstance(axes, list):
        result = []
        for row in axes:
            if isinstance(row, RecordingAxes):
                result.append(row)
            elif isinstance(row, list):
                result.extend(row)
        return result
    return [axes]


def _in_order_of_letters(
    panel_captions: List[str], numbers: List[Optional[int]]
) -> List[str]:
    """The captions as the recipe and the .tex file count them: A, B, C, ..."""
    pairs = [(n, c) for n, c in zip(numbers, panel_captions) if n is not None]
    if [n for n, _ in pairs] == list(range(len(panel_captions))):
        return panel_captions
    out = [""] * (max((n for n, _ in pairs), default=-1) + 1)
    for number, caption in pairs:
        out[number] = caption or ""
    return out


def render_compose_captions(
    fig: RecordingFigure,
    axes: Union[RecordingAxes, np.ndarray, List[RecordingAxes]],
    caption: Optional[str],
    panel_captions: Optional[List[str]],
    numbers: Optional[List[Optional[int]]] = None,
) -> None:
    """Render caption text onto a composed figure.

    Persist caption in fig.record and render as fig.text. ``numbers`` say
    which letter each axes has (0 is A, None is an empty cell), so a panel
    caption bears the letter of its panel. Without them the axes are counted.
    """
    flat = _flatten_axes(axes)
    if numbers is None:
        numbers = list(range(len(flat)))
    if panel_captions and len(panel_captions) < len(flat):
        filled = [i for i, number in enumerate(numbers) if number is not None]
        if len(panel_captions) == len(filled):
            # one caption per panel, none for the empty cells
            flat = [flat[i] for i in filled]
            numbers = [numbers[i] for i in filled]
    mpl_fig = fig._fig if hasattr(fig, "_fig") else fig

    # Fail loud on caption content that breaks downstream LaTeX (FR-CAP-001).
    from .._captions._validate import check_caption_latex_safe

    check_caption_latex_safe(caption, "the composed figure caption")
    for i, cap in enumerate(panel_captions or []):
        check_caption_latex_safe(cap, f"the panel {chr(ord('A') + i)} caption")

    # Persist in record for round-trip (canonical — kept even in manuscript
    # mode; only the on-canvas DRAW is suppressed below).
    if caption is not None:
        fig.record.caption = caption
    if panel_captions:
        fig.record.figure_panel_captions = _in_order_of_letters(panel_captions, numbers)

    from .._captions._manuscript_mode import is_manuscript_mode

    _manuscript = is_manuscript_mode()

    # --- Figure-level caption (rendered FIRST so the additive caption band has
    # already grown the figure and shifted the panels up; the per-panel captions
    # below are then placed against the final post-band panel positions instead
    # of stale pre-band ones). add_figure_caption suppresses its own draw in
    # manuscript mode, so this stays a no-op on the canvas there. ---
    if caption:
        from .._captions._public import add_figure_caption

        add_figure_caption(fig, caption, position="bottom")

    # --- Per-panel captions: render label + text above each panel ---
    # Suppressed in manuscript mode (LaTeX typesets them from the .tex sidecar).
    if panel_captions and not _manuscript:
        mpl_fig.canvas.draw()
        renderer = mpl_fig.canvas.get_renderer()
        to_figure = mpl_fig.transFigure.inverted()
        gap = renderer.points_to_pixels(2)
        for ax, number, cap_text in zip(flat, numbers, panel_captions):
            # Skip panels with no caption text so auto-assembled lists with
            # gaps (some sources carry a caption, some don't) don't draw a
            # bare "(C)" label with nothing after it.
            if number is None or not (cap_text and str(cap_text).strip()):
                continue
            label = chr(ord("A") + number)
            raw = ax._ax if hasattr(ax, "_ax") else ax
            pos = raw.get_position()
            x_center = pos.x0 + pos.width / 2.0
            y_caption = pos.y1 + 0.02
            extent = _panel_extent([raw], renderer)
            if extent is not None:
                _, y_above_panel = to_figure.transform((extent.x0, extent.y1 + gap))
                y_caption = max(y_caption, float(y_above_panel))
            text = f"({label}) {cap_text}"
            text_kwargs = {"fontsize": 8, "ha": "center", "va": "bottom"}
            mpl_fig.text(
                x_center,
                y_caption,
                text,
                transform=mpl_fig.transFigure,
                **text_kwargs,
            )
            # Record each per-panel caption as a figure-level text so it REPLAYS
            # on reproduce. figure_texts are re-rendered via fig.text(), whose
            # default transform is transFigure -- matching the absolute x/y
            # captured here. Without this the panel captions rendered live but
            # were dropped on reproduce (only the figure-level caption, which
            # routes through add_figure_caption, round-tripped).
            if hasattr(fig, "record"):
                fig.record.figure_texts.append(
                    {
                        "x": x_center,
                        "y": y_caption,
                        "s": text,
                        "kwargs": dict(text_kwargs),
                    }
                )


__all__ = [
    "render_compose_captions",
]
