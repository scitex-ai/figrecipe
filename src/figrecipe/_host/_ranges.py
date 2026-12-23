#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which numbers the settings of a figure may have in a host.

A number can decide how long matplotlib works: how many bins, how wide a line,
how far an image filter reaches. The settings that do so are listed here, each
with its range. Any other number may be up to :data:`_UNLISTED`, a wide bound for
settings of a later matplotlib. Numbers that say *where* something is or *what*
a value is have no bound: they do not decide how long a drawing takes, and a
refused ordinary figure is worse than a slow one.
"""

import math
import re
from typing import Any, Iterator, Tuple

from ._hosting import HostRefusal, is_hosted


def _named(names: str, *found: Any) -> dict:
    return dict.fromkeys(names.split(), found if len(found) > 1 else (0, *found))


#: Positions, sizes, dates and values, in the units of the data or of the page.
_OF_THE_DATA = frozenset(
    """
    a anchor args arr_2d array baseline bbox_to_anchor binrange bottom bounds c
    center clim clip cmax cmin conf_intervals conf_mat_2d data dataset dx dy ends
    extents fc fs h hh hue hue_norm label labels left lineoffsets linelengths
    linthresh loc mincnt n origin p picker pmax precision pthresh pvalue range
    right rotation scale seed slope spike_times_list starts stat statistic step
    text thresh ticks top threshold u units usermedians v value values vmax vmin w
    weights where ww zorder
    """.split()
)
_OF_THE_DATA_BY_FORM = re.compile(
    r"[xyz]{1,2}\d*$|[xyz]_?(min|max|lim|len|err|pos|range|data|partial|s|text)"
    r"|.*(date|time|width|height|extent|offset|position|point|limit|_x|_y|_mm|_px"
    r"|_value|_1d|_2d|_list)s?$|pos[ab]$|ys_|xy"
)


def _is_of_the_data(name: str) -> bool:
    return name in _OF_THE_DATA or bool(_OF_THE_DATA_BY_FORM.match(name))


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
    **_named("bins maxlags points n_boot random_state", 100_000),
    **_named("lut chunksize errorevery", 1_000_000),
    "nbins": (0, 10_000),
    "bootstrap": (0, 100_000),
    **_named("nfft noverlap pad_to", 10_000_000),
    **_named("gridsize levels n_levels ncol ncols nrows rcount ccount", 1000),
    **_named("ndivs numpoints scatterpoints k_depth num_arrows", 100),
    **_named("hinting_factor kerning_factor fonttype", 64),
    "markerscale": (0, 10),
    "density": (0, 50),
    "filterrad": (0, 10),
    "order": (0, 20),
    "compression": (0, 9),
    "nchunk": (10, 1_000_000),
    "markevery": (1e-4, 1_000_000),
    "minlength": (0, 1000),
    "maxlength": (0, 1000),
    "integration_max_step_scale": (0.01, 1000),
    "integration_max_error_scale": (0.01, 1000),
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
#: A number under any other name. A call whose work grows with its square still
#: ends in seconds: measured on one core, the correlation of two signals of
#: 40,000 values takes 0.2 seconds, so 100,000 take between one and two.
_UNLISTED = 100_000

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
    """The numbers of a value that matter for its range."""
    if is_number(value):
        yield value
    elif getattr(value, "dtype", None) is not None:
        if value.dtype.kind in "iuf" and value.size and (lists or value.ndim == 0):
            sizes = abs(value.astype(float)).ravel()
            yield float(sizes.max())
            some = sizes[sizes > 0]
            if some.size:
                yield float(some.min())
    elif lists and isinstance(value, (list, tuple)):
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


def _check_unlisted(path: str, name: str, value: Any) -> None:
    if _is_of_the_data(name):
        return
    for number in _numbers(value, True):
        if math.isfinite(number):
            _check_range(path, number, 0, _UNLISTED)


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
    elif is_number(value) and name.endswith(("_mm", "_pt")):
        if re.search("line|trace|marker|thickness|font|scatter", name):
            _check_range(path, value, 0, _POINTS)
    _check_form(path, name, value)


def check_rcparam(name: str, value: Any) -> None:
    """Check a matplotlib setting; every number in it has a range."""
    if not is_hosted():
        return
    last = name.rsplit(".", 1)[-1].casefold()
    if last in _RANGES or (last == "width" and "tick" in name):
        for number in _numbers(value, True):
            _check_range(name, number, *_RANGES.get(last, (0, _POINTS)))
    elif last != "sketch" and not last.endswith("_pattern"):
        _check_unlisted(name, last, value)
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
    if name in ("bins", "levels", "order") and not is_number(value):
        if hasattr(value, "__len__") and not isinstance(value, str):
            if len(value) > _RANGES[name][1] and name != "order":
                refuse(f"{len(value):,} {name}", short(_RANGES[name][1]))
        return  # edges given one by one, a rule by name, or a sequence of names
    if name in _RANGES:
        for number in _numbers(value, True):
            _check_range(path, number, *_RANGES[name])
    elif name not in ("dashes", "linestyle", "linestyles", "ls", "sketch_params"):
        _check_unlisted(path, name, value)
    _check_form(path, name, value)


def _check_form(path: str, name: str, value: Any) -> None:
    """Settings whose work does not follow from one number."""
    if isinstance(value, str):
        if name == "hatch" and len(value) > 50:
            refuse(f"a hatch of {len(value):,} signs", 50)
        if name in ("boxstyle", "arrowstyle", "connectionstyle"):
            for part, number in _IN_TEXT.findall(value):
                _check_range(
                    f"{path}: {part}",
                    float(number),
                    *_RANGES.get(part.casefold(), (0, _UNLISTED)),
                )
        for number in _SPACE.findall(value) if "hspace" in value else ():
            _check_range("hspace", float(number), 0, 1000)
    elif not isinstance(value, (list, tuple)) or not value:
        return
    elif name in ("dashes", "linestyle", "linestyles", "ls") or name.endswith(
        "_pattern"
    ):
        _check_dashes(value)
    elif name in ("sketch", "sketch_params"):
        for number, low in zip(value, (0, 1, 0)):
            if is_number(number):
                _check_range(path, number, low, 1000)
    elif name == "marker" and is_number(value[0]):
        _check_range(path, value[0], 0, 1000)


def _check_dashes(value: Any) -> None:
    for part in value:
        if isinstance(part, (list, tuple)):
            _check_dashes(part)
    lengths = [abs(part) for part in value if is_number(part)]
    if len(lengths) == len(value) and not 0.1 <= math.fsum(lengths) <= 1_000_000:
        raise HostRefusal(
            f"This figure has dashes {list(value)!r:.60}. Here a pattern may be from "
            "0.1 to 1,000,000 points long. Change it in the recipe, or draw the "
            "figure on your own computer."
        )


def is_listed(name: str) -> bool:
    """True for a setting that is known to decide how long a drawing takes."""
    return name.casefold() in _RANGES


def range_of(name: str) -> Tuple[float, float]:
    """The range of a listed setting."""
    return _RANGES[name]


__all__ = [
    "check_argument",
    "check_rcparam",
    "check_setting",
    "is_listed",
    "is_number",
    "range_of",
    "refuse",
    "short",
]

# EOF
