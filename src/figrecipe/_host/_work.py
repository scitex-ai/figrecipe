#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How much work one plotting call asks for in a host.

:mod:`_ranges` looks at each number alone. Here are the calls whose work is a
product: bins on both sides, segments times the length of a transform, repeats
times the data, letters times the size of the text.
"""

import inspect
import math
from typing import Any, Dict

from ._hosting import is_hosted
from ._limits import MAX_VALUES, weight
from ._ranges import (
    check_argument,
    check_ticks,
    is_listed,
    is_number,
    refuse,
    short,
)
from ._text import as_number

_LEVELS = ("contour", "contourf", "tricontour", "tricontourf")
_SPECTRA = ("specgram", "psd", "csd", "cohere")
_DENSITIES = ("violinplot", "stx_violin", "joyplot", "kdeplot", "histplot")
#: Plots whose work grows faster than their data.
_MOST_DATA = {
    "acorr": 100_000,
    "xcorr": 200_000,
    "regplot": 200_000,
    "residplot": 200_000,
    "swarmplot": 50_000,
    "tricontour": 500_000,
    "tricontourf": 500_000,
    "tripcolor": 500_000,
    "triplot": 500_000,
    "streamplot": 4_000_000,
}
#: Bins of a two-dimensional histogram, both sides multiplied.
_MOST_CELLS = 4_000_000
#: Markers, or letters, times the square of their size in points.
_MOST_INK = 1_000_000_000
_MOST_LETTER_INK = 100_000_000
#: Simple steps of one compiled call; about ten seconds.
_MOST_STEPS = 1_000_000_000
#: Places times points of a smoothed density. Measured with seaborn on one
#: core: 200 x 200 places for 10,000 points take three seconds.
_MOST_KERNELS = 2_000_000_000


def _by_name(function: str, args: list, kwargs: dict) -> Dict[str, Any]:
    """Every argument under its name, also those given by position."""
    from matplotlib.axes import Axes

    given = dict(kwargs)
    method = getattr(Axes, function, None)
    if method is None:
        return given
    try:
        found = list(inspect.signature(method).parameters.values())[1:]
    except (TypeError, ValueError):
        return given
    # ``*args`` takes everything from its place on, as ``plot`` does. Without it,
    # matplotlib still accepts by position what it now wants by keyword.
    several = [p.kind is p.VAR_POSITIONAL for p in found]
    found = found[: several.index(True)] if True in several else found
    for parameter, value in zip(found, args):
        given.setdefault(parameter.name, value)
    if function in _LEVELS and is_number(_plain(args[-1] if args else None)):
        given.setdefault("levels", args[-1])
    return given


def _plain(value: Any) -> Any:
    """A single number, also when it is written as a text or alone in a list."""
    while isinstance(value, (list, tuple)) and len(value) == 1:
        value = value[0]
    if getattr(value, "size", None) == 1 and hasattr(value, "item"):
        value = value.item()
    return as_number(value)


def _count(value: Any) -> int:
    import numpy as np

    if value is None or isinstance(value, (str, dict)) or is_number(value):
        return 0
    if isinstance(value, (list, tuple)):
        return sum(_count(v) or 1 for v in value)
    return int(np.size(value))


def _number(value: Any, otherwise: float) -> float:
    value = _plain(value)
    return float(value) if is_number(value) else float(otherwise)


def check_call(function: str, args: Any, kwargs: dict) -> None:
    """Refuse one plotting call that would work too long; only in a host."""
    if not is_hosted():
        return
    seaborn = function.startswith("sns.")
    function = function.removeprefix("sns.")
    args = list(args)
    given = kwargs if seaborn else _by_name(function, args, kwargs)
    for name, value in given.items():
        if (name == "s" and function == "text") or (name == "size" and seaborn):
            continue  # what the text says, and a column of the data
        if name not in kwargs and not is_listed(name):
            continue  # given by position, so it is data
        check_argument(name, _plain(value) if is_listed(name) else value)
    amount = sum(weight(v) for v in (*args, *kwargs.values()))
    most = _MOST_DATA.get(function, MAX_VALUES)
    if amount > most:
        refuse(f"{amount:,} values in one '{function}'", short(most))
    if function in ("hist2d", "histplot", "hexbin"):
        _check_cells(function, given)
    if function in ("hist", "histplot"):
        _check_automatic_bins(given)
    if function in ("plot", "scatter"):
        _check_ink(function, given, args)
    if function in _LEVELS:
        levels = given.get("levels", 10)
        levels = _number(levels, max(_count(levels), 10))
        _check_product(
            "levels", levels, max(map(_count, args), default=0), "values", _MOST_STEPS
        )
    if function in _SPECTRA:
        _check_spectrum(function, given)
    if function == "tick_params":
        check_ticks(given)
    if function == "boxplot":
        _check_product(
            "bootstrap",
            _number(given.get("bootstrap"), 0),
            _count(given.get("x")),
            "values",
        )
    if function in _DENSITIES:
        _check_density(function, given, max(map(_count, (*args, *kwargs.values())), default=0))
    _check_letters(function, given, args)


def _check_product(
    name: str, number: float, times: float, of: str, most: int = MAX_VALUES
) -> None:
    if number * times > most:
        refuse(
            f"'{name}' set to {number:,.6g} for {times:,.0f} {of}",
            f"{most / times:,.6g} for that many, or fewer {of}",
        )


def _check_density(function: str, given: dict, points: int) -> None:
    """Every point adds to every place where the density is drawn."""
    name = "points" if "points" in given else "gridsize"
    places = _number(given.get(name), 200)
    both = function == "kdeplot" and given.get("y") is not None
    if places ** (2 if both else 1) * points <= _MOST_KERNELS:
        return
    most = _MOST_KERNELS / max(points, 1)
    most = math.sqrt(most) if both else most
    if given.get(name) is None:
        most = _MOST_KERNELS / places ** (2 if both else 1)
        refuse(f"a '{function}' of {points:,} points", f"{most:,.0f} points")
    refuse(
        f"'{name}' set to {places:,.0f} for {points:,} points",
        f"{most:,.0f} for that many",
    )


def _check_spectrum(function: str, given: dict) -> None:
    """Segments of the signal, each transformed at its padded length."""
    long = _count(given.get("x"))
    window = max(_number(given.get("NFFT"), 256), 1)
    overlap = _number(given.get("noverlap"), 128 if function == "specgram" else 0)
    segments = max(long - overlap, 0) / max(window - overlap, 1) + 1
    padded = max(_number(given.get("pad_to"), window), window)
    # a complex number counts for two values
    name = "NFFT" if given.get("pad_to") is None else "pad_to"
    _check_product(name, padded, segments, "segments", MAX_VALUES // 2)


def _check_letters(function: str, given: dict, args: list) -> None:
    longest = max(
        (len(v) for v in (*args, *given.values()) if isinstance(v, str)), default=0
    )
    size = given.get("fontsize", given.get("size"))
    size = _number(size, 12)
    if longest and longest * size**2 > _MOST_LETTER_INK:
        refuse(
            f"'fontsize' set to {size:g} for a text of {longest:,} letters",
            f"{math.sqrt(_MOST_LETTER_INK / longest):.0f} for that many",
        )


def _check_ink(function: str, given: dict, args: list) -> None:
    import numpy as np

    size = _plain(given.get("s", 0))
    if function == "plot":
        size = _number(given.get("markersize", given.get("ms")), 0) ** 2
    if size is None or isinstance(size, str):
        return
    try:
        sizes = np.asarray(size, dtype=float).ravel()
    except (TypeError, ValueError):
        return
    markers = 1 if sizes.size > 1 else max(map(_count, args), default=0)
    if float(sizes.sum()) * markers > _MOST_INK:
        name = "markersize" if function == "plot" else "s"
        given_size = math.sqrt(sizes.max()) if function == "plot" else sizes.max()
        limit = _MOST_INK / (markers * sizes.size)
        limit = math.sqrt(limit) if function == "plot" else limit
        refuse(
            f"'{name}' set to {given_size:g} for {markers * sizes.size:,} markers",
            f"{limit:,.0f} for that many",
        )


def _check_cells(function: str, given: dict) -> None:
    bins = given.get("gridsize" if function == "hexbin" else "bins")
    if bins is None or isinstance(bins, str):
        return
    bins = _plain(bins)
    if is_number(bins):
        sides = [bins, 1 if function == "hexbin" else bins]
        if function == "histplot" and given.get("y") is None:
            sides = [bins]
    else:
        sides = [_number(b, _count(b)) for b in list(bins)[:2]]
    if math.prod(sides) > _MOST_CELLS:
        name = "gridsize" if function == "hexbin" else "bins"
        shape = " x ".join(f"{side:,.0f}" for side in sides)
        refuse(f"'{name}' set to {shape} cells", f"{short(_MOST_CELLS)} cells")


def _check_automatic_bins(given: dict) -> None:
    """Bins of a chosen width, or a width found from the data ("auto")."""
    import numpy as np

    data, bins, width = given.get("x"), given.get("bins"), given.get("binwidth")
    if width is None and not isinstance(bins, str):
        return
    for part in data if isinstance(data, (list, tuple)) else [data]:
        try:
            values = np.asarray(part, dtype=float).ravel()
        except (TypeError, ValueError):
            continue
        values = values[np.isfinite(values)]
        if values.size < 2:
            continue
        found = _plain(width)
        if found is None and bins in ("auto", "fd"):
            low, high = np.percentile(values, [25, 75])
            found = 2 * (high - low) / values.size ** (1 / 3)
        if is_number(found) and found:
            check_argument("bins", float(np.ptp(values) / abs(found)))


__all__ = ["check_call"]

# EOF
