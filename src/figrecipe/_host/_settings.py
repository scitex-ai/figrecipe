#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which matplotlib settings a recipe may set.

A recipe carries the ``rcParams`` it was drawn with. Opening someone's recipe
applies them, on a researcher's machine as well as in a host, so only the
settings that describe how a figure looks are applied. The list says what is
allowed; a setting that is not on it is not applied, whatever a newer
matplotlib adds.
"""

from typing import Any

from ._hosting import HostRefusal

#: Groups in which every setting is about appearance.
_GROUPS = (
    "axes.",
    "axes3d.",
    "boxplot.",
    "contour.",
    "date.",
    "errorbar.",
    "font.",
    "grid.",
    "hatch.",
    "hist.",
    "image.",
    "legend.",
    "lines.",
    "markers.",
    "mathtext.",
    "patch.",
    "pcolor.",
    "pcolormesh.",
    "polaraxes.",
    "scatter.",
    "svg.",
    "xaxis.",
    "xtick.",
    "yaxis.",
    "ytick.",
)
_SINGLE = frozenset(
    """
    _internal.classic_mode agg.path.chunksize
    figure.autolayout figure.edgecolor figure.facecolor figure.frameon
    figure.labelsize figure.labelweight figure.titlesize figure.titleweight
    path.simplify path.simplify_threshold path.sketch path.snap
    pdf.compression pdf.fonttype pdf.inheritcolor pdf.use14corefonts
    ps.fonttype ps.papersize ps.useafm
    savefig.bbox savefig.edgecolor savefig.facecolor savefig.orientation
    savefig.pad_inches savefig.transparent
    text.antialiased text.color text.hinting text.hinting_factor
    text.kerning_factor text.language text.parse_math
    """.split()
)
_LAYOUT = ("figure.constrained_layout.", "figure.subplot.")
#: LaTeX text, when the person who draws chose it (see ``_tex_choice``).
_TEX = ("text.usetex", "text.latex.", "pgf.")
#: Settings of the machine or the session. A recipe may hold them because the
#: author's own configuration did; they are left out without a word.
_MACHINE = frozenset(
    """
    backend backend_fallback interactive toolbar timezone datapath
    docstring.hardcopy examples.directory figure.dpi figure.figsize
    figure.max_open_warning figure.raise_window path.effects
    ps.distiller.res ps.usedistiller savefig.directory savefig.dpi
    savefig.format
    """.split()
)
_MACHINE_GROUPS = ("animation.", "keymap.", "macosx.", "tk.", "webagg.")


def may_set(name: str) -> bool:
    """True for a setting that a recipe may carry and that is applied."""
    if name.startswith(_TEX):
        from ._tex_choice import tex_is_chosen

        return tex_is_chosen()  # never in a host
    return name in _SINGLE or name.startswith(_GROUPS + _LAYOUT)


def of_the_machine(name: str) -> bool:
    """True for a setting that is left out of a figure without a message."""
    return name in _MACHINE or name.startswith(_MACHINE_GROUPS)


def refuse_setting(name: str, value: Any) -> None:
    """Refuse a setting a recipe may not set; an empty value is no setting."""
    if may_set(name) or of_the_machine(name) or name.startswith(_TEX):
        return  # LaTeX text has its own rule and message, in ``_tex``
    if value is None or (isinstance(value, (str, list, tuple, dict)) and not value):
        return
    raise HostRefusal(
        f"This figure sets '{name}'. A recipe may set how a figure looks, and "
        "this setting does something else. Remove it from the recipe's "
        "'rcparams' to open the figure."
    )


__all__ = ["may_set", "of_the_machine", "refuse_setting"]

# EOF
