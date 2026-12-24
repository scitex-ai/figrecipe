#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fit caption lines to the figure's content width, measured in the font.

``wrap_caption_lines`` wraps by CHARACTER count (``wrap_width``, default 80).
That only works when 80 characters happen to fit the figure: on a narrow
figure, or in a script whose glyphs are wider than Latin letters (Japanese,
Chinese, Korean), a line runs past the axes. Justification then computes a
negative inter-word gap, the words overlap, and the overflowing ink widens the
saved image. CJK text also has no spaces, so a whole sentence is one "word"
that ``textwrap`` cannot break.

:func:`fit_caption_lines` keeps the character-wrapped lines when they all fit
(so captions that rendered correctly before render identically) and otherwise
re-flows the paragraph, measuring each candidate with the figure's own
renderer. Breaks fall at spaces, or between any two CJK characters, never
before closing punctuation such as ``、。）``.
"""

import re
from typing import Any, List

__all__ = ["contains_cjk", "content_width_inches", "fit_caption_lines"]

_CJK = (
    "　-ヿ"  # CJK punctuation, hiragana, katakana
    "㐀-䶿"  # CJK extension A
    "一-鿿"  # CJK unified ideographs
    "가-힯"  # Hangul syllables
    "豈-﫿"  # CJK compatibility ideographs
    "＀-￯"  # half/full-width forms
)
_CJK_RE = re.compile(f"[{_CJK}]")
_TOKEN_RE = re.compile(f"[{_CJK}]|[^\\s{_CJK}]+|\\s+")
# Never start a line with these (kinsoku shori, plus ASCII closers).
_NO_LINE_START = set("、。，．・：；？！）」』】〕〉》ー々…,.;:!?)]}")


def contains_cjk(text: str) -> bool:
    """True when ``text`` has a CJK character (laid out without spaces)."""
    return bool(_CJK_RE.search(text))


def content_width_inches(mpl_fig: Any) -> float:
    """Width the caption may use: the bounding box of the visible axes."""
    w_in = float(mpl_fig.get_size_inches()[0])
    axes = [ax for ax in mpl_fig.axes if ax.get_visible()]
    if axes:
        x0 = min(ax.get_position().x0 for ax in axes)
        x1 = max(ax.get_position().x1 for ax in axes)
    else:
        x0, x1 = mpl_fig.subplotpars.left, mpl_fig.subplotpars.right
    return max(0.0, (x1 - x0) * w_in)


def _text_width_inches(mpl_fig: Any, renderer: Any, text: str, font_pt: float):
    t = mpl_fig.text(0, 0, text, fontsize=font_pt)
    try:
        return t.get_window_extent(renderer).width / mpl_fig.dpi
    finally:
        t.remove()


def _break_line(line: str, fits) -> List[str]:
    """Greedy re-break of one line; ``fits(candidate) -> bool``."""
    out: List[str] = []
    current = ""
    pending_space = False
    for token in _TOKEN_RE.findall(line):
        if token.isspace():
            pending_space = bool(current)
            continue
        joiner = " " if pending_space else ""
        candidate = current + joiner + token
        pending_space = False
        if not current or fits(candidate) or token in _NO_LINE_START:
            current = candidate
        else:
            out.append(current)
            current = token
    if current:
        out.append(current)
    return out or [line]


def fit_caption_lines(mpl_fig: Any, lines: List[str], font_pt: float) -> List[str]:
    """Re-break the lines of ``lines`` that are wider than the content width.

    Lines that fit are returned unchanged. Settles the figure's layout first so
    the measured width is the one the caption will be placed under.
    """
    try:
        from .._api._save_layout import settle_constrained_layout

        settle_constrained_layout(mpl_fig)
    except Exception:
        mpl_fig.canvas.draw()
    span = content_width_inches(mpl_fig)
    if span <= 0:
        return list(lines)
    renderer = mpl_fig.canvas.get_renderer()

    def fits(candidate: str) -> bool:
        return _text_width_inches(mpl_fig, renderer, candidate, font_pt) <= span

    if all(fits(line) for line in lines):
        return list(lines)
    # Re-flow the whole paragraph, so a re-broken line's remainder joins the
    # next line instead of leaving a short fragment.
    return _break_line(" ".join(lines), fits)


# EOF
