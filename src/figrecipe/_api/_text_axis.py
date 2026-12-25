#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An x axis given as text: dates, category labels, or numbers written as text.

One :class:`TextAxis` serves one axes of a declarative spec. It reads the x
values of every plot on that axes, decides once what the text means, and at the
end puts readable ticks on the axis:

==========  ==============================  ===================================
kind        example                         position on the axis
==========  ==============================  ===================================
``date``    ``"2025-10"``, ``"2025-10-01"``  its true time (irregular gaps show)
``number``  ``"1.5"``, ``"2024"``           its value
``label``   ``"A"``, ``"10月"``             0, 1, 2, ... in the order given
==========  ==============================  ===================================

Dates and labels go to matplotlib as ``datetime64`` and text arrays, which the
recorder already stores and replays, so a recipe keeps the real x values. A
tick always shows the text exactly as the caller wrote it. An axes with a bar
chart is always a ``label`` axis: bars need equal spacing.

Anything ambiguous raises ``ValueError``; nothing is dropped or guessed.
"""

import re
import warnings
from typing import Any, Dict, List, Optional

import numpy as np

_DATE = re.compile(r"\d{4}-\d{2}(-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?)?)?")
_NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?")

#: Plot types whose x may be text, and the spec key that holds the x values.
#: (The mean/median family keeps its samples in ``x`` and its x values in ``y``.)
_X_KEY = {
    t: "x"
    for t in (
        "line",
        "plot",
        "step",
        "errorbar",
        "scatter",
        "stem",
        "fill_between",
        "stackplot",
        "semilogy",
        "semilogx",
        "loglog",
        "bar",
    )
}

#: Plot types whose x axis is logarithmic: names and dates have no place on it.
_LOG_X = ("semilogx", "loglog")


def register_x_types(types, key: str) -> None:
    """Declare that the spec key ``key`` of these plot types holds x values."""
    _X_KEY.update({t: key for t in types})


def _texts(raw: Any, values: Any) -> Optional[List[str]]:
    """The x values as a list of text, or None when they are not text."""
    if isinstance(raw, (list, tuple)):
        # The caller's own list: np.array([1, "A"]) would hide the mix as text.
        items = list(raw)
    elif getattr(getattr(values, "dtype", None), "kind", "O") in "fiubcMm":
        return None
    else:
        items = list(np.asarray(values, dtype=object))
    is_text = [isinstance(v, str) for v in items]
    if not any(is_text):
        return None
    if all(is_text):
        return [str(v) for v in items]
    at = is_text.index(False)
    odd = items[at]
    if odd is None or odd != odd:
        raise ValueError(f"x has no value at position {at + 1}; give every point an x.")
    text = items[is_text.index(True)]
    raise ValueError(
        f"x mixes text ({text!r}) and other values ({odd!r} at position {at + 1}). "
        "Give all numbers, or write them all as text."
    )


def _repeats(texts: List[str]) -> str:
    """Which labels occur more than once, where (from 1), and what to do."""
    places: Dict[str, List[int]] = {}
    for i, text in enumerate(texts, 1):
        places.setdefault(text, []).append(i)
    repeated = [
        f"{text!r} appears {len(at)} times (positions "
        f"{', '.join(map(str, at[:-1]))} and {at[-1]})"
        for text, at in places.items()
        if len(at) > 1
    ]
    more = f", and {len(repeated) - 3} more labels repeat" if len(repeated) > 3 else ""
    return (
        f"x repeats a label: {'; '.join(repeated[:3])}{more}. Points with the same "
        "label would share one place. Make each label unique. If these are months "
        "of different years, add the year from your data, in the form 2025年10月 "
        "and 2026年10月 (example years only)."
    )


def _as_dates(texts: List[str]) -> Optional[np.ndarray]:
    """ISO dates as ``datetime64``, or None when any item is not one."""
    if not all(_DATE.fullmatch(t) for t in texts):
        return None
    longest = max(len(t) for t in texts)
    unit = "D" if longest <= 10 else "s" if longest <= 19 else "us"
    try:
        return np.array(texts, dtype=f"datetime64[{unit}]")
    except ValueError:
        return None  # e.g. the fiscal year "2025-26": a label, not a month


def _is_sequence(value: Any) -> bool:
    if value is None or isinstance(value, str) or getattr(value, "ndim", 1) == 0:
        return False
    return hasattr(value, "__len__")


def _is_nested(values: Any) -> bool:
    """True for a list of series rather than one series."""
    return _is_sequence(values) and len(values) > 0 and _is_sequence(values[0])


def _check_lengths(
    plot_type: str, x: Any, others: Dict[str, Any], by_row: bool
) -> None:
    """Every series drawn against x must have one value per x.

    ``by_row``: a nested list holds one series per row (stacked layers, repeated
    samples), as opposed to matplotlib's one series per column.
    """
    if _is_nested(x):
        return
    for name, values in others.items():
        if not _is_sequence(values):
            continue
        nested = by_row and _is_nested(values)
        for i, row in enumerate(values if nested else [values]):
            if len(row) != len(x):
                which = f"{name}[{i}]" if nested else name
                raise ValueError(
                    f"{plot_type}: x has {len(x)} values but {which} has "
                    f"{len(row)}. Give one value per x."
                )


def _check_bars(plot_type: str, labels: Any, lengths: Any) -> None:
    """A bar needs a number as its length. matplotlib would draw text as 0, 1, 2, ..."""
    also = "To plot a column of a file, also give data_file."
    if isinstance(lengths, str):
        raise ValueError(
            f"{plot_type}: {lengths!r} is text where the lengths of the bars belong. {also}"
        )
    if not _is_sequence(lengths):
        return
    if isinstance(labels, str):
        raise ValueError(
            f"{plot_type}: {labels!r} is one piece of text, not a list of labels. {also}"
        )
    text = next((v for v in lengths if isinstance(v, str)), None)
    if text is not None:
        raise ValueError(
            f"{plot_type}: the lengths of the bars must be numbers, not text "
            f"({str(text)!r}). Are labels and lengths the wrong way round?"
        )


class TextAxis:
    """The x axis of one axes, read from all of its plots."""

    def __init__(self, as_labels: bool = False):
        self.kind: Optional[str] = None
        self._as_labels = as_labels
        self._has_numbers = False
        self._ticks: Dict[str, float] = {}  # text as written -> position

    def read(self, plot_type: str, raw: Dict[str, Any], data: Dict[str, Any]) -> None:
        """Check one plot's x values and convert them in ``data`` in place.

        ``raw`` holds the spec entries as given, ``data`` the resolved arrays;
        both are keyed by spec key (``x``, ``y``, ``y2``, ``xerr``, ...).
        """
        if plot_type in ("bar", "barh"):
            _check_bars(plot_type, data.get("x"), data.get("y"))
        if plot_type == "barh" and _is_sequence(data.get("x")):
            # Its labels stand on the y axis, so they are not this axis's to place;
            # a column of a file must still arrive as text, one label per bar.
            labels = _texts(raw.get("x"), data["x"])
            if labels is not None:
                if len(set(labels)) < len(labels):
                    raise ValueError(f"barh: {_repeats(labels)}")
                data["x"] = np.array(labels)
        key = _X_KEY.get(plot_type)
        x = data.get(key) if key else None
        if x is None:
            return
        if key == "y":  # samples (rows) by x values (columns)
            others = {"values": data.get("x")}
        else:
            names = ("y", "y1", "y2", "y_lower", "y_middle", "y_upper")
            others = {k: data.get(k) for k in names}

        if isinstance(x, str):
            if others.get("y") is not None and not _is_sequence(others["y"]):
                return  # a single bar: x="A", y=3
            raise ValueError(
                f"x={x!r} is one piece of text, not a list of values. To plot a "
                "column of a file, also give data_file."
            )
        if not _is_sequence(x):
            return
        by_row = key == "y" or plot_type == "stackplot"
        _check_lengths(plot_type, x, others, by_row)

        texts = _texts(raw.get(key), x)
        if texts is None:
            self._has_numbers = True
        else:
            data[key] = self._convert(plot_type, texts)
            if plot_type in _LOG_X and self.kind != "number":
                raise ValueError(
                    f"{plot_type}: a logarithmic x axis needs numbers, but x holds "
                    f"{self.kind}s ({texts[0]!r}). Use a line plot, or semilogy for a "
                    "logarithmic y axis."
                )
            if self.kind != "number" and data.get("xerr") is not None:
                raise ValueError(f"xerr needs a numeric x, but x holds {self.kind}s.")
        if self._has_numbers and self.kind == "date":
            raise ValueError("x holds dates in one plot and plain numbers in another.")

    def _convert(self, plot_type: str, texts: List[str]) -> np.ndarray:
        from matplotlib.dates import date2num

        dates = None if self._as_labels else _as_dates(texts)
        if dates is not None:
            kind, values, positions = "date", dates, date2num(dates)
        elif not self._as_labels and all(_NUMBER.fullmatch(t) for t in texts):
            values = np.array(texts, dtype=float)
            kind, positions = "number", values
        else:
            kind, values, positions = "label", np.array(texts), None
        if self.kind not in (None, kind):
            raise ValueError(
                f"x holds {self.kind}s in one plot and {kind}s in another; "
                "give every plot on the same axes the same kind of x."
            )
        self.kind = kind

        if kind == "label":
            if plot_type != "scatter" and len(set(texts)) < len(texts):
                raise ValueError(f"{plot_type}: {_repeats(texts)}")
            # Same rule as matplotlib's category axis: order of first use.
            for text in texts:
                self._ticks.setdefault(text, float(len(self._ticks)))
        else:
            for text, position in zip(texts, positions):
                self._ticks.setdefault(text, float(position))
        return values

    # ── positions named elsewhere in the spec (limits, brackets, notes) ──────

    def position(self, value: Any, where: str) -> Any:
        """The axis position of ``value``: a number, or an x value as written."""
        if self.kind is None or value is None:
            return value
        if isinstance(value, str):
            if value in self._ticks:
                return self._ticks[value]
            if self.kind == "date":
                from matplotlib.dates import date2num

                dates = _as_dates([value])
                if dates is not None:
                    return float(date2num(dates)[0])
            elif self.kind == "number" and _NUMBER.fullmatch(value):
                return float(value)
            raise ValueError(f"{where}={value!r} is not on the x axis of {self.kind}s.")
        if self.kind == "date":
            # The example uses the caller's own dates, so it can be copied.
            in_time = sorted(self._ticks, key=self._ticks.get)
            example = [in_time[0], in_time[-1]] if where == "xlim" else in_time[0]
            raise ValueError(
                f"{where} was given the number {value:g}, but x holds dates. "
                f"Pass dates instead, written like x, e.g. {where}={example!r}."
            )
        return value

    def place(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """A copy of ``spec`` with every x position in axis coordinates."""
        if self.kind is None:
            return spec
        out = dict(spec)
        if out.get("xlim") is not None:
            out["xlim"] = [self.position(v, "xlim") for v in out["xlim"]]
        ticks = out.get("xticks")
        if isinstance(ticks, list):
            out["xticks"] = [self.position(v, "xticks") for v in ticks]
        elif isinstance(ticks, dict) and ticks.get("positions") is not None:
            places = [self.position(v, "xticks") for v in ticks["positions"]]
            out["xticks"] = {**ticks, "positions": places}
        if out.get("stat_annotations"):
            out["stat_annotations"] = [
                self._place_pair(ann)
                if "pairs" in ann
                else {
                    **ann,
                    "x1": self.position(ann.get("x1", 0), "x1"),
                    "x2": self.position(ann.get("x2", 1), "x2"),
                }
                for ann in out["stat_annotations"]
            ]
        if out.get("annotations"):
            out["annotations"] = [
                {**ann, "xy": (self.position(ann["xy"][0], "xy"), ann["xy"][1])}
                if "xy" in ann
                else ann
                for ann in out["annotations"]
            ]
        return out

    def _place_pair(self, ann: Dict[str, Any]) -> Dict[str, Any]:
        """A bracket between two x values that it names, if both are here."""
        for pair in ann["pairs"]:
            places = [self._ticks.get(str(name)) for name in pair]
            if None not in places:
                return {**ann, "x1": places[0], "x2": places[1]}
        return ann

    # ── ticks ────────────────────────────────────────────────────────────────

    def fit_ticks(self, ax: Any) -> None:
        """Show the x values as written, as many as fit without overlapping.

        Dates and numbers are thinned: the reader can fill in the gaps. Names
        cannot be guessed, so they are turned before any is left out, and
        leaving one out warns.
        """
        if self.kind is None:
            return
        mpl_ax = getattr(ax, "_ax", ax)
        lo, hi = sorted(mpl_ax.get_xlim())
        ticks = sorted((p, t) for t, p in self._ticks.items() if lo <= p <= hi)
        if not ticks:
            return
        positions = np.array([p for p, _ in ticks])
        labels = [t for _, t in ticks]
        y = np.full(len(positions), mpl_ax.get_ylim()[0])
        px = mpl_ax.transData.transform(np.column_stack([positions, y]))[:, 0]
        widths, height = _measure(mpl_ax, labels)

        rotation: Dict[str, Any] = {}
        if _clear(px, widths, height):
            if self.kind == "label":
                return  # matplotlib's category axis already shows every label
            keep = list(range(len(labels)))
        else:
            spacing = float(np.min(np.abs(np.diff(px))))
            in_order = self.kind != "label" or (
                _as_dates(labels) is not None
                or all(_NUMBER.fullmatch(t) for t in labels)
            )
            if not in_order and spacing >= 1.15 * height:
                keep = list(range(len(labels)))
                if spacing >= 1.6 * height:
                    rotation = {"rotation": 45, "ha": "right"}
                    rotation["rotation_mode"] = "anchor"
                else:
                    rotation = {"rotation": 90}
            else:
                keep = _thin(px, widths, height)
                if not in_order:
                    warnings.warn(
                        f"Only {len(keep)} of {len(labels)} x labels fit; make the "
                        "figure wider or the labels shorter to show them all.",
                        stacklevel=2,
                    )
        ax.set_xticks(
            [float(positions[i]) for i in keep],
            labels=[labels[i] for i in keep],
            **rotation,
        )


def _measure(mpl_ax: Any, labels: List[str]):
    """Drawn width of each label and the line height, in pixels."""
    from matplotlib.text import Text

    fig = mpl_ax.figure
    font = mpl_ax.xaxis.get_major_ticks(1)[0].label1.get_fontproperties()
    renderer = fig._get_renderer()

    def extent(text: str):
        box = Text(0, 0, text, fontproperties=font, figure=fig).get_window_extent(
            renderer
        )
        return box.width, box.height

    if len(labels) > 300:  # never all shown; the longest one decides
        width, height = extent(max(labels, key=lambda t: len(t.encode())))
        return np.full(len(labels), width), height
    sizes = [extent(t) for t in labels]
    return np.array([w for w, _ in sizes]), max(h for _, h in sizes)


def _clear(px: np.ndarray, widths: np.ndarray, height: float) -> bool:
    """True when neighbouring labels leave a readable gap between them."""
    need = (widths[:-1] + widths[1:]) / 2 + 0.6 * height
    return bool(np.all(np.abs(np.diff(px)) >= need))


def _thin(px: np.ndarray, widths: np.ndarray, height: float) -> List[int]:
    """Indices of a readable subset: every k-th label, or as many as fit."""
    n = len(px)
    every = [0]
    for k in range(1, n):
        kept = list(range(0, n, k))
        if _clear(px[kept], widths[kept], height):
            every = kept
            break
    if len(every) >= 3:
        return every
    packed = [0]  # unevenly spaced dates: a regular step would show too few
    for i in range(1, n):
        pair = [packed[-1], i]
        if _clear(px[pair], widths[pair], height):
            packed.append(i)
    return max(every, packed, key=len)


__all__ = ["TextAxis", "register_x_types"]

# EOF
