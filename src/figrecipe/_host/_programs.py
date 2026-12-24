#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which other programs a figure may use inside a host.

On a researcher's own machine figrecipe uses Graphviz, the Mermaid program or
LaTeX when they are installed. A host draws with figrecipe and matplotlib alone.
A host that wants one of the others names it::

    FIGRECIPE_PROGRAMS=dot

Several names are separated by commas. LaTeX is never among them (see ``_tex``).
"""

import os

from ._hosting import HostRefusal, is_hosted

#: The programs and services figrecipe itself knows how to use.
KNOWN = ("dot", "mmdc", "mermaid.ink", "bash")


def offers(program: str) -> bool:
    """True when figures here may use ``program``."""
    if not is_hosted():
        return True
    named = os.environ.get("FIGRECIPE_PROGRAMS", "").split(",")
    return program in {name.strip() for name in named}


def check_program(program: str) -> None:
    """Refuse a program that is not offered here; nothing outside a host."""
    if not offers(program):
        raise HostRefusal(
            f"This figure needs the program '{program}', which is not available "
            "here. Draw it on your own computer, or build the diagram with "
            "figrecipe's own boxes and arrows."
        )


__all__ = ["KNOWN", "check_program", "offers"]

# EOF
