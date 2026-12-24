#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which numbers the settings of a figure may have in a host.

A number can decide how long matplotlib works: how many bins, how wide a line,
how far an image filter reaches. The settings that do so are listed here, each
with its range, and only they are judged. Every other number passes: most say
*where* something is or *what* a value is, and a refused ordinary figure is worse
than a slow one. The working limit of a turn stands behind the list.
"""

import math
import re
from typing import Any, Iterator, Tuple

from ._hosting import HostRefusal, is_hosted
from ._text import as_number, check_format, is_format


def _named(names: str, *found: Any) -> dict:
    return dict.fromkeys(names.split(), found if len(found) > 1 else (0, *found))


_POINTS = 1000  # 1000 points are 35 cm

#: ``name: (smallest, largest)``. The smallest value holds for numbers other
#: than zero; both are compared without the sign.
_RANGES = {
    # widths and sizes in points
    **_named(
        "arrowsize capsize capthick elinewidth errwidth fliersize fontsize "
        "hatch_linewidth labelsize linewidth linewidths lw markeredgewidth "
        "markersize mew minsize ms mutation_scale size title_fontsize titlesize",
        _POINTS,
    ),
    **_named("s sizes", _POINTS**2),
    # how many, and how fine
    **_named("bins points n_boot", 100_000),
    "lut": (0, 1_000_000),
    "nbins": (0, 10_000),
    "bootstrap": (0, 100_000),
    **_named("nfft pad_to", 10_000_000),
    **_named("gridsize levels n_levels ncol ncols nrows rcount ccount", 1000),
    **_named("ndivs numpoints scatterpoints k_depth", 100),
    "hinting_factor": (0, 64),
    "markerscale": (0, 10),
    "density": (0, 50),
    "filterrad": (0, 10),
    "order": (0, 20),
    "nchunk": (10, 1_000_000),
    "markevery": (1e-4, 1_000_000),
    # a logarithmic axis has one tick for each power of its base
    **_named("base basex basey", 1.5, 1_000_000),
    "tooth_size": (0.1, 1000),
}
#: Settings a style names, wherever they are in a description.
_OF_A_STYLE = frozenset(
    "fontsize title_fontsize labelsize titlesize markersize linewidth linewidths "
    "lw markeredgewidth elinewidth capsize capthick filterrad ndivs".split()
)
#: figrecipe's own diagrams and graphs, in units of the page, and the results
#: of a test that belong to a plot.
_OWN = ("diagram_data", "schematic_data", "graph_data", "stats")
#: Settings of which a list may have as many numbers as there are plots or
#: points. A list under another name is taken for data, such as the ``points`` of
#: a polygon.
_ONE_FOR_EACH = frozenset(
    "s sizes linewidth linewidths lw markeredgewidth mew elinewidth hatch_linewidth "
    "fontsize gridsize".split()
)

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_IN_TEXT = re.compile(rf"(\w+)\s*=\s*({_NUMBER})")
_SPACE = re.compile(rf"\\hspace\s*\{{\s*({_NUMBER})")


def refuse(what: str, limit: Any) -> None:
    raise HostRefusal(
        f"This figure has {what}. The limit here is {limit}. Make it smaller, "
        "or draw the figure on your own computer."
    )


def short(value: Any) -> str:
    return f"{value:,}" if isinstance(value, int) else f"{value:g}"


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _numbers(value: Any, lists: bool) -> Iterator[float]:
    """The numbers of a value that matter for its range.

    A text that is a number counts as one. So does the only entry of a list:
    matplotlib takes it out.
    """
    value = as_number(value)
    if is_number(value):
        yield value
    elif getattr(value, "dtype", None) is not None:
        if not lists and value.size != 1:
            return
        if value.dtype.kind in "USO":
            yield from _numbers(value.tolist(), True)
        elif value.dtype.kind in "iuf" and value.size:
            sizes = abs(value.astype(float)).ravel()
            yield float(sizes.max())
            some = sizes[sizes > 0]
            if some.size:
                yield float(some.min())
    elif isinstance(value, (list, tuple)) and (lists or len(value) == 1):
        for part in value:
            yield from _numbers(part, True)


def _check_range(path: str, number: float, low: float, high: float) -> None:
    size = abs(number)
    if size <= high and (size >= low or not size):
        return
    raise HostRefusal(
        f"This figure has '{path}' set to {short(number)}. Here it may be from "
        f"{short(low)} to {short(high)}. Change it in the recipe, or draw the "
        "figure on your own computer."
    )


def check_setting(path: str, value: Any) -> None:
    """Check one setting of a description; a no-op outside a host.

    A description may hold a table or statistics, whose names say nothing about
    drawing. Only the sizes of text, lines and markers are looked at here; the
    arguments of a call are checked when it is drawn.
    """
    if not is_hosted():
        return
    name = str(path).rsplit(".", 1)[-1].casefold()
    if name in _OF_A_STYLE:
        for number in _numbers(value, False):
            _check_range(path, number, *_RANGES[name])
    elif is_number(as_number(value)) and name.endswith(("_mm", "_pt")):
        if re.search("line|trace|marker|thickness|font|scatter", name):
            _check_range(path, as_number(value), 0, _POINTS)
    _check_form(path, name, value)


def check_rcparam(name: str, value: Any) -> None:
    """Check a matplotlib setting."""
    if not is_hosted():
        return
    if isinstance(value, dict):  # the cycle of styles: a list for each setting
        for key, part in value.items():
            check_rcparam(f"{name}.{key}", part)
        return
    last = name.rsplit(".", 1)[-1].casefold()
    if last in _RANGES or (last == "width" and "tick" in name):
        for number in _numbers(value, True):
            _check_range(name, number, *_RANGES.get(last, (0, _POINTS)))
    _check_form(name, last, value)


def check_argument(path: str, value: Any) -> None:
    """Check an argument of a plotting call, with everything inside it."""
    if path in _OWN:
        return
    if isinstance(value, dict):
        for key, part in value.items():
            check_argument(f"{path}.{key}", part)
        return
    name = path.rsplit(".", 1)[-1].casefold()
    value = as_number(value) if name in _RANGES else value
    if name in ("bins", "levels", "order") and not is_number(value):
        if hasattr(value, "__len__") and not isinstance(value, str):
            if len(value) > _RANGES[name][1] and name != "order":
                refuse(f"{len(value):,} {name}", short(_RANGES[name][1]))
        return  # edges given one by one, a rule by name, or a sequence of names
    if name in _RANGES:
        for number in _numbers(value, name in _ONE_FOR_EACH):
            _check_range(path, number, *_RANGES[name])
    _check_form(path, name, value)


def _check_form(path: str, name: str, value: Any) -> None:
    """Settings whose work does not follow from one number."""
    if isinstance(value, str):
        if (
            is_format(name)
            or "autoformatter" in path
            or (name == "labels" and "{" in value)
        ):
            check_format(path, value)
        if name == "hatch" and len(value) > 50:
            refuse(f"'{path}' set to {len(value):,} signs", "50 signs")
        if name in ("boxstyle", "arrowstyle", "connectionstyle"):
            for part, number in _IN_TEXT.findall(value):
                if part.casefold() in _RANGES:
                    _check_range(
                        f"{path}: {part}", float(number), *_RANGES[part.casefold()]
                    )
        for number in _SPACE.findall(value) if "hspace" in value else ():
            _check_range("hspace", float(number), 0, 1000)
    elif not isinstance(value, (list, tuple)) or not value:
        return
    elif name in ("dashes", "linestyle", "linestyles", "ls") or name.endswith(
        "_pattern"
    ):
        _check_dashes(path, value)
    elif name in ("sketch", "sketch_params"):
        for number, low in zip(map(as_number, value), (0, 1, 0)):
            if is_number(number):
                _check_range(path, number, low, 1000)
    elif name == "marker" and is_number(as_number(value[0])):
        _check_range(path, as_number(value[0]), 0, 1000)


def _check_dashes(path: str, value: Any) -> None:
    for part in value:
        if isinstance(part, (list, tuple)):
            _check_dashes(path, part)
    lengths = [abs(part) for part in map(as_number, value) if is_number(part)]
    if len(lengths) == len(value) and not 0.1 <= math.fsum(lengths) <= 1_000_000:
        raise HostRefusal(
            f"This figure has '{path}' set to {list(value)!r:.60}. Here a pattern may "
            "be from 0.1 to 1,000,000 points long. Change it in the recipe, or draw the "
            "figure on your own computer."
        )


def is_listed(name: str) -> bool:
    """True for a setting that is known to decide how long a drawing takes."""
    return name.casefold() in _RANGES or is_format(name.casefold())


def check_ticks(settings: dict) -> None:
    """The size of tick marks, whose names mean the data in other calls."""
    for name, most in (("length", 100_000), ("width", _POINTS)):
        for number in _numbers(settings.get(name), True):
            _check_range(name, number, 0, most)


def range_of(name: str) -> Tuple[float, float]:
    """The range of a listed setting."""
    return _RANGES[name]


__all__ = [
    "check_argument",
    "check_rcparam",
    "check_setting",
    "check_ticks",
    "is_listed",
    "is_number",
    "range_of",
    "refuse",
    "short",
]

# EOF
