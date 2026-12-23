#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How much work one figure may ask a host for.

In a host one figure is drawn at a time, so a figure that takes minutes keeps
everybody waiting. The working limit of a turn (``_turn``) ends most of them;
it cannot end one long call into compiled code. The limits here stand in front
of those: how many values, panels and calls a figure has, and how large the
numbers are that decide how long a single call works.

They are far above real figures (the largest recipe found while choosing them
had 1,452 values, 56 calls, 3 panels and 10 levels of nesting), and they hold
inside a host only.
"""

import math
import re
from typing import Any, Iterable, Tuple

from ._hosting import HostRefusal, is_hosted

#: Values in a recipe or another description, counted after shared parts are
#: written out, together with the numbers in its data files.
MAX_VALUES = 20_000_000
MAX_DEPTH = 100
MAX_PANELS = 400
MAX_CALLS = 20_000
#: The text of a recipe, and one data file when it is unpacked.
MAX_RECIPE_BYTES = 5_000_000
MAX_DATA_BYTES = 100_000_000
MAX_TEXT = 100_000

#: Largest value by the last part of a setting's name.
_POINTS = 1000  # 1000 points are 35 cm
_LARGEST = {
    **dict.fromkeys(
        "fontsize title_fontsize labelsize titlesize size markersize ms "
        "linewidth linewidths lw markeredgewidth mew elinewidth capsize "
        "capthick minsize markerscale".split(),
        _POINTS,
    ),
    "s": _POINTS**2,
    "bins": 100_000,
    "nbins": 10_000,
    "points": 100_000,
    "gridsize": 1000,
    "levels": 1000,
    "n_levels": 1000,
    "ndivs": 100,
    "numpoints": 100,
    "scatterpoints": 100,
    "scatteryoffsets": 100,
    "density": 50,
    "lut": 65_536,
    "hinting_factor": 64,
    "chunksize": 10_000_000,
    "nfft": 10_000_000,
    "pad_to": 10_000_000,
    "rcount": 1000,
    "ccount": 1000,
}
#: Any other number among the matplotlib settings of a recipe.
_LARGEST_SETTING = 1_000_000

_COUNTED = ("hist", "hist2d", "hexbin")
_LEVELS = ("contour", "contourf", "tricontour", "tricontourf")
#: Plots whose work grows faster than their data.
_MOST_DATA = {
    "acorr": 100_000,
    "xcorr": 100_000,
    "tricontour": 500_000,
    "tricontourf": 500_000,
    "tripcolor": 500_000,
    "triplot": 500_000,
    "streamplot": 4_000_000,
}
#: Bins of a two-dimensional histogram, both sides multiplied.
_MOST_CELLS = 4_000_000
#: Markers times the square of their size in points.
_MOST_INK = 1_000_000_000


def _refuse(what: str, limit: Any) -> None:
    raise HostRefusal(
        f"This figure has {what}. The limit here is {limit}. Make it smaller, "
        "or draw the figure on your own computer."
    )


def _short(value: Any) -> str:
    return f"{value:,}" if isinstance(value, int) else f"{value:g}"


def _numbers(value: Any, lists: bool) -> Iterable[float]:
    """The numbers of a scalar or, on request, of a plain list."""
    if isinstance(value, (list, tuple)):
        return [v for v in value if _is_number(v)] if lists else []
    if getattr(value, "ndim", None) == 0:
        value = value.item()
    return [value] if _is_number(value) else []


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_setting(
    path: str, value: Any, of_matplotlib: bool = False, lists: bool = False
) -> None:
    """Refuse one named setting that is too large; a no-op outside a host.

    ``lists``: also look at the numbers of a list. Without it a list is taken
    for data, whose column may have any name.
    """
    if not is_hosted():
        return
    name = str(path).rsplit(".", 1)[-1].casefold()
    if name in ("bins", "levels") and hasattr(value, "__len__"):
        if len(value) > _LARGEST[name] and not isinstance(value, str):
            _refuse(f"{len(value):,} {name}", _short(_LARGEST[name]))
        return  # edges given one by one, or a rule by name
    limit = _LARGEST.get(name, _LARGEST_SETTING if of_matplotlib else None)
    if limit is not None:
        for number in _numbers(value, lists or of_matplotlib):
            if not abs(number) <= limit:  # also refuses NaN
                _refuse(f"'{path}' set to {_short(number)}", _short(limit))
    if name == "dtype" and isinstance(value, str):
        found = re.search(r"\d+", value.split("[")[0])
        if found and int(found[0]) > 10_000:
            _refuse(f"text of type '{value[:40]}'", "10,000 letters")
    elif name == "hatch" and isinstance(value, str) and len(value) > 50:
        _refuse(f"a hatch of {len(value):,} signs", 50)
    elif name in ("dashes", "linestyle", "ls") or name.endswith("_pattern"):
        _check_dashes(value)
    elif name == "sketch" and isinstance(value, (list, tuple)) and len(value) > 1:
        if _is_number(value[1]) and not value[1] >= 1:
            _refuse("a 'path.sketch' with waves shorter than a pixel", "1 pixel")
    elif name == "marker" and isinstance(value, (list, tuple)) and value:
        if _is_number(value[0]) and not value[0] <= 1000:
            _refuse(f"a marker with {_short(value[0])} corners", 1000)


def _check_dashes(value: Any) -> None:
    if not isinstance(value, (list, tuple)) or not value:
        return
    pattern = value[1] if isinstance(value[-1], (list, tuple)) else value
    lengths = _numbers(pattern, True)
    if lengths and len(lengths) == len(pattern) and not sum(lengths) >= 0.1:
        _refuse("dashes shorter than 0.1 points", "0.1 points")


_LEAVES = (str, bytes, int, float, bool, type(None))


def _children(node: Any):
    if isinstance(node, dict):
        return node.values()
    if isinstance(node, (list, tuple)):
        return node
    if hasattr(node, "__dataclass_fields__"):
        return vars(node).values()
    return ()


def check_amount(*given: Any) -> None:
    """Refuse a description that is too large; a no-op outside a host.

    A part that is used in many places (a YAML alias) is counted in each of
    them, because that is what drawing it costs. Every part is visited once.
    """
    if not is_hosted():
        return
    known = {}  # id -> (values, depth) of a finished part
    open_parts = set()
    todo = [(node, False) for node in given]
    while todo:
        node, ready = todo.pop()
        key = id(node)
        if key in known and not ready:
            continue
        if ready:
            open_parts.discard(key)
            values, depth = 1, 0
            for child in _children(node):
                more, below = _measure(child, known)
                values, depth = values + more, max(depth, below + 1)
            if values > MAX_VALUES:
                _refuse(f"more than {MAX_VALUES:,} values", _short(MAX_VALUES))
            if depth > MAX_DEPTH:
                _refuse(f"parts nested {depth} deep", MAX_DEPTH)
            known[key] = (values, depth)
            continue
        if key in open_parts:
            _refuse("a part that contains itself", "a description that ends")
        children = _children(node)
        if isinstance(node, (list, tuple)) and all(
            issubclass(kind, _LEAVES) for kind in set(map(type, node))
        ):
            _check_texts(node)
            if len(node) > MAX_VALUES:
                _refuse(f"{len(node):,} values", _short(MAX_VALUES))
            known[key] = (len(node) + 1, 1)
            continue
        open_parts.add(key)
        todo.append((node, True))
        for child in children:
            if isinstance(child, str):
                _check_texts((child,))
            elif not isinstance(child, _LEAVES):
                todo.append((child, False))


def _check_texts(values: Iterable[Any]) -> None:
    for value in values:
        if isinstance(value, str) and len(value) > MAX_TEXT:
            _refuse(f"a text of {len(value):,} letters", _short(MAX_TEXT))


def _measure(node: Any, known: dict) -> Tuple[int, int]:
    if isinstance(node, _LEAVES):
        return 1, 0
    if id(node) in known:
        return known[id(node)]
    return _weight(node), 0


def _weight(value: Any) -> int:
    """How many values an array counts for: a number of eight bytes is one."""
    if getattr(value, "dtype", None) is None:
        return len(value) if isinstance(value, (list, tuple)) else 1
    if value.dtype.kind in "biufc":
        return max(value.nbytes // 8, 1)
    return max(value.size, 1)


def check_values(number: int) -> None:
    """Refuse too many numbers from data files; a no-op outside a host."""
    if is_hosted() and number > MAX_VALUES:
        _refuse(f"{number:,} values", _short(MAX_VALUES))


def check_panels(rows: int, columns: int) -> None:
    """Refuse a grid with too many panels; a no-op outside a host."""
    if is_hosted() and rows * columns > MAX_PANELS:
        _refuse(f"{rows:,} x {columns:,} panels", f"{MAX_PANELS} panels")


def check_calls(number: int) -> None:
    """Refuse a figure of too many plotting calls; a no-op outside a host."""
    if is_hosted() and number > MAX_CALLS:
        _refuse(f"{number:,} plotting calls", _short(MAX_CALLS))


def check_bytes(size: int, name: Any, limit: int = MAX_DATA_BYTES) -> None:
    """Refuse a file that is too large to read; a no-op outside a host."""
    if is_hosted() and size > limit:
        _refuse(
            f"a file '{getattr(name, 'name', name)}' of {size / 1e6:,.0f} MB",
            f"{limit // 1_000_000} MB",
        )


def check_unpacked(archive: Any, name: Any) -> None:
    """Refuse an ``.npz`` file that is too large when it is unpacked."""
    members = getattr(getattr(archive, "zip", None), "infolist", list)()
    check_bytes(sum(member.file_size for member in members), name)


def check_call(function: str, args: Any, kwargs: dict) -> None:
    """Refuse one plotting call that would work too long; only in a host."""
    if not is_hosted():
        return
    import numpy as np

    function = function.removeprefix("sns.")
    for name, value in kwargs.items():
        check_setting(name, value, lists=True)
    args = list(args)
    if function in ("hist", "hist2d") and len(args) > (function == "hist2d") + 1:
        check_setting("bins", args[(function == "hist2d") + 1])
    if function in _LEVELS and args and np.ndim(args[-1]) == 0:
        check_setting("levels", args[-1])
    if function == "specgram" and len(args) > 1:
        check_setting("nfft", args[1])
    given = [*args, *kwargs.values()]
    amount = sum(_weight(v) for v in given)
    if amount > _MOST_DATA.get(function, MAX_VALUES):
        _refuse(
            f"{amount:,} values in one '{function}'",
            _short(_MOST_DATA.get(function, MAX_VALUES)),
        )
    if function in ("hist2d", "histplot", "displot", "hexbin"):
        _check_cells(function, args, kwargs)
    if function in ("hist", "histplot", "displot") and args:
        _check_automatic_bins(args[0], kwargs)
    if function in ("plot", "scatter") and args:
        size = kwargs.get("s", args[2] if len(args) > 2 else 0)
        if function == "plot":
            marker = kwargs.get("markersize", kwargs.get("ms", 0)) or 0
            size = marker**2 if _is_number(marker) else 0
        ink = _total_ink(size, np.size(args[0]))
        if ink > _MOST_INK:
            _refuse("too many markers of this size", "a smaller marker size")


def _total_ink(size: Any, markers: int) -> float:
    import numpy as np

    if size is None or isinstance(size, str):
        return 0.0
    try:
        sizes = np.asarray(size, dtype=float).ravel()
    except (TypeError, ValueError):
        return 0.0
    if sizes.size and sizes.max() > _POINTS**2:
        _refuse(f"a marker of size {sizes.max():g}", _short(_POINTS**2))
    return float(sizes.sum()) if sizes.size > 1 else float(sizes.sum()) * markers


def _check_cells(function: str, args: list, kwargs: dict) -> None:
    import numpy as np

    name = "gridsize" if function == "hexbin" else "bins"
    bins = kwargs.get(name, args[2] if function == "hist2d" and len(args) > 2 else None)
    if bins is None or isinstance(bins, str):
        return
    if np.ndim(bins) == 0:
        sides = [bins, bins if function == "hist2d" else 1]
    else:
        sides = [b if np.ndim(b) == 0 else np.size(b) for b in list(bins)[:2]]
    sides = [float(side) for side in sides if _is_number(side)]
    for side in sides:
        check_setting(name, side)
    if math.prod(sides) > _MOST_CELLS:
        _refuse(f"{math.prod(sides):,.0f} cells", _short(_MOST_CELLS))


def _check_automatic_bins(data: Any, kwargs: dict) -> None:
    """Bins of a chosen width, or a width found from the data ("auto")."""
    import numpy as np

    bins, width = kwargs.get("bins"), kwargs.get("binwidth")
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
        found = width
        if found is None and bins in ("auto", "fd"):
            low, high = np.percentile(values, [25, 75])
            found = 2 * (high - low) / values.size ** (1 / 3)
        if _is_number(found) and found:
            check_setting("bins", float(np.ptp(values) / abs(found)))


__all__ = [
    "MAX_CALLS",
    "MAX_DATA_BYTES",
    "MAX_DEPTH",
    "MAX_PANELS",
    "MAX_RECIPE_BYTES",
    "MAX_VALUES",
    "check_amount",
    "check_bytes",
    "check_call",
    "check_calls",
    "check_panels",
    "check_setting",
    "check_unpacked",
    "check_values",
]

# EOF
