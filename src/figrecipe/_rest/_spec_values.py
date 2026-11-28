#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_rest/_spec_values.py

"""Leaf value checks and allow-lists for a spec received over the API.

Everything a caller sends reaches matplotlib only after it passed one of the
checkers below. They accept plain JSON values (numbers, short strings,
booleans, arrays of numbers) and refuse everything else, so no spec value is
ever used as a path, an import name, a callable, or a matplotlib object.

The keyword allow-list (:data:`PLOT_KWARGS`) is deliberately small: scalar
styling options whose values are checked by type and range. Keywords that
take objects or callables (``transform``, ``norm``, ``path_effects``,
``clip_path``, ``picker``, ``url``, ``gid``, ``autopct`` ...) are refused,
as is any keyword not listed.
"""

from __future__ import annotations

import math
import re

#: Longest label / title / tick label / annotation text, in characters.
MAX_TEXT = 200
#: Longest figure caption, in characters.
MAX_CAPTION = 1000
#: Deepest nesting of a data array (3 = an RGB(A) image).
MAX_DEPTH = 3
#: Largest magnitude of a data value (keeps float conversion exact enough).
MAX_MAGNITUDE = 1e300

LINESTYLES = ("-", "--", "-.", ":", "solid", "dashed", "dashdot", "dotted", "none")
MARKERS = (
    ".", ",", "o", "v", "^", "<", ">", "1", "2", "3", "4", "8", "s", "p", "P",
    "*", "h", "H", "+", "x", "X", "D", "d", "|", "_", "none",
)  # fmt: skip
SCALES = ("linear", "log", "symlog", "logit")
HALIGN = ("left", "center", "right")
VALIGN = ("top", "center", "bottom", "baseline", "center_baseline")
FONTWEIGHTS = ("normal", "bold", "light", "heavy")
STAT_STYLES = ("stars", "p_value", "both", "bracket_only")

_COLOR_RE = re.compile(r"^[#A-Za-z0-9:_. -]{1,40}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class Problems:
    """Collects ``{field, code, message}`` entries (first 50 kept)."""

    LIMIT = 50

    def __init__(self) -> None:
        self.errors: list = []
        self.limits: list = []

    def add(self, field: str, code: str, message: str) -> None:
        if len(self.errors) < self.LIMIT:
            self.errors.append({"field": field, "code": code, "message": message})

    def over(self, field: str, code: str, message: str) -> None:
        """A cap (points, panels, pixels) was exceeded: answered as 413."""
        self.limits.append({"field": field, "code": code, "message": message})


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def number(p: Problems, field: str, value, lo: float, hi: float):
    """A finite number in ``[lo, hi]``, as float (``None`` when refused)."""
    if not is_number(value) or not math.isfinite(value):
        p.add(field, "type", "expected a finite number")
        return None
    if not lo <= value <= hi:
        p.add(field, "range", f"must be between {lo} and {hi}")
        return None
    return float(value)


def integer(p: Problems, field: str, value, lo: int, hi: int):
    if isinstance(value, bool) or not isinstance(value, int):
        p.add(field, "type", "expected an integer")
        return None
    if not lo <= value <= hi:
        p.add(field, "range", f"must be between {lo} and {hi}")
        return None
    return value


def boolean(p: Problems, field: str, value):
    if not isinstance(value, bool):
        p.add(field, "type", "expected true or false")
        return None
    return value


def text(p: Problems, field: str, value, limit: int = MAX_TEXT):
    """A short string. Mathtext (``$...$``) renders; TeX (usetex) never runs."""
    if not isinstance(value, str):
        p.add(field, "type", "expected a string")
        return None
    if len(value) > limit:
        p.add(field, "too_long", f"at most {limit} characters")
        return None
    if _CONTROL_RE.search(value):
        p.add(field, "invalid", "control characters are not allowed")
        return None
    return value


def choice(p: Problems, field: str, value, allowed):
    if not isinstance(value, str) or value not in allowed:
        p.add(field, "enum", f"must be one of {', '.join(map(str, allowed))}")
        return None
    return value


def color(p: Problems, field: str, value):
    """A named or hex colour string, or 3/4 numbers in [0, 1]."""
    from matplotlib.colors import is_color_like

    if isinstance(value, list) and len(value) in (3, 4):
        if all(is_number(v) and 0 <= v <= 1 for v in value):
            return [float(v) for v in value]
    elif isinstance(value, str) and _COLOR_RE.match(value) and is_color_like(value):
        return value
    p.add(field, "invalid_color", "expected a colour name, #hex or [r, g, b(, a)]")
    return None


def colors(p: Problems, field: str, value, limit: int = 1000):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        p.add(field, "type", f"expected an array of 1..{limit} colours")
        return None
    out = [color(p, f"{field}[{i}]", v) for i, v in enumerate(value)]
    return None if any(v is None for v in out) else out


def colormap(p: Problems, field: str, value):
    from matplotlib import colormaps

    if not isinstance(value, str) or value not in colormaps:
        p.add(field, "invalid_colormap", "expected a named matplotlib colormap")
        return None
    return value


def texts(p: Problems, field: str, value, limit: int = 1000):
    if not isinstance(value, list) or len(value) > limit:
        p.add(field, "type", f"expected an array of at most {limit} strings")
        return None
    out = [text(p, f"{field}[{i}]", v) for i, v in enumerate(value)]
    return None if any(v is None for v in out) else out


class Counter:
    """Counts numeric values across the whole spec (the points cap)."""

    def __init__(self) -> None:
        self.values = 0


def data(p: Problems, field: str, value, counter: Counter):
    """Inline numeric data: an array of numbers/null, or arrays of those.

    A string is refused wherever data is expected: the renderer would treat
    it as a file path or a CSV column name.
    """
    if isinstance(value, str):
        p.add(
            field,
            "string_not_allowed",
            "data must be inline JSON numbers, not a string",
        )
        return None
    if not isinstance(value, list):
        p.add(field, "type", "expected an array of numbers (or arrays of numbers)")
        return None
    return _array(p, field, value, counter, 1)


def _array(p: Problems, field: str, value: list, counter: Counter, depth: int):
    if depth > MAX_DEPTH:
        p.add(field, "too_deep", f"arrays nest at most {MAX_DEPTH} levels")
        return None
    out = []
    for i, item in enumerate(value):
        if isinstance(item, list):
            inner = _array(p, f"{field}[{i}]", item, counter, depth + 1)
            if inner is None:
                return None
            out.append(inner)
        elif item is None:
            counter.values += 1
            out.append(None)
        elif is_number(item) and math.isfinite(item) and abs(item) <= MAX_MAGNITUDE:
            counter.values += 1
            out.append(float(item))
        else:
            code = "string_not_allowed" if isinstance(item, str) else "type"
            p.add(f"{field}[{i}]", code, "expected a finite number or null")
            return None
    return out


def data_or_number(p: Problems, field: str, value, counter: Counter):
    """``yerr``/``xerr``: one number for every point, or one per point."""
    if is_number(value):
        return number(p, field, value, 0, MAX_MAGNITUDE)
    return data(p, field, value, counter)


def _num(lo, hi):
    return lambda p, f, v, c: number(p, f, v, lo, hi)


def _int(lo, hi):
    return lambda p, f, v, c: integer(p, f, v, lo, hi)


def _choice(*allowed):
    return lambda p, f, v, c: choice(p, f, v, allowed)


def _bool(p, f, v, c):
    return boolean(p, f, v)


def _color(p, f, v, c):
    return color(p, f, v)


_BIG = 1e12

#: Matplotlib keywords a plot entry may carry, each with its value check.
PLOT_KWARGS = {
    "label": lambda p, f, v, c: text(p, f, v),
    "color": _color,
    "edgecolor": _color,
    "facecolor": _color,
    "ecolor": _color,
    "markerfacecolor": _color,
    "markeredgecolor": _color,
    "colors": lambda p, f, v, c: colors(p, f, v),
    "cmap": lambda p, f, v, c: colormap(p, f, v),
    "alpha": _num(0, 1),
    "linewidth": _num(0, 50),
    "linestyle": _choice(*LINESTYLES),
    "marker": _choice(*MARKERS),
    "markersize": _num(0, 100),
    "markeredgewidth": _num(0, 50),
    "elinewidth": _num(0, 50),
    "capsize": _num(0, 50),
    "capthick": _num(0, 50),
    "s": _num(0, 1e4),
    "bins": _int(1, 1000),
    "range": lambda p, f, v, c: pair(p, f, v),
    "density": _bool,
    "cumulative": _bool,
    "stacked": _bool,
    "histtype": _choice("bar", "barstacked", "step", "stepfilled"),
    "width": _num(0, _BIG),
    "height": _num(0, _BIG),
    "bottom": _num(-_BIG, _BIG),
    "left": _num(-_BIG, _BIG),
    "align": _choice("center", "edge"),
    "orientation": _choice("vertical", "horizontal"),
    "zorder": _num(-1000, 1000),
    "vmin": _num(-_BIG, _BIG),
    "vmax": _num(-_BIG, _BIG),
    "levels": _int(1, 100),
    "gridsize": _int(1, 200),
    "interpolation": _choice("none", "nearest", "bilinear", "bicubic", "antialiased"),
    "aspect": _choice("auto", "equal"),
    "origin": _choice("upper", "lower"),
    "shading": _choice("flat", "nearest", "auto", "gouraud"),
    "where": _choice("pre", "post", "mid"),
    "notch": _bool,
    "vert": _bool,
    "showmeans": _bool,
    "showmedians": _bool,
    "showextrema": _bool,
    "showfliers": _bool,
    "whis": _num(0, 100),
    "NFFT": _int(16, 4096),
    "noverlap": _int(0, 4095),
    "Fs": _num(1e-9, _BIG),
    "maxlags": _int(1, 10_000),
    "labels": lambda p, f, v, c: texts(p, f, v),
    "yerr": data_or_number,
    "xerr": data_or_number,
}


def pair(p: Problems, field: str, value):
    """Two finite numbers (``xlim``, ``range``, an annotation ``xy``)."""
    if not (isinstance(value, list) and len(value) == 2):
        p.add(field, "type", "expected [low, high]")
        return None
    out = [number(p, f"{field}[{i}]", v, -_BIG, _BIG) for i, v in enumerate(value)]
    return None if any(v is None for v in out) else out


def built_in_styles() -> tuple:
    """The named style presets (and ``_DARK`` variants); never a path."""
    from ..styles._style_loader import _PRESET_ALIASES, list_presets

    names = set(list_presets()) | set(_PRESET_ALIASES)
    return tuple(sorted(names | {f"{n}_DARK" for n in names}))


# EOF
