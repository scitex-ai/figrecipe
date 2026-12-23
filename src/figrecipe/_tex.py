#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""When a figure may use a real TeX installation.

matplotlib draws ``$x^2$`` with its own mathtext, which needs no TeX and works
everywhere. With ``usetex`` it runs LaTeX instead. That is fine on a
researcher's own machine and is not offered inside a host.

Two layers, both here:

* :func:`check_offered` reads what a figure was given (a recipe, a style, an
  override, a declarative spec) and refuses the TeX settings by name, with a
  message that says what to change. A font named by its file is refused in the
  same pass: a host offers its installed fonts by family name.
* :func:`guard_tex` stands where matplotlib starts a TeX program. In a host
  the program is not started, whatever led there. Elsewhere it runs with TeX's
  own limits on files and commands switched on.
"""

import os
import subprocess
from typing import Any

from ._hosting import HostRefusal, is_hosted

#: TeX's own switches: files only below its working folder and its own trees,
#: and no other programs.
TEX_LIMITS = {"openin_any": "p", "openout_any": "p", "shell_escape": "f"}

TEX_PROGRAMS = frozenset(
    "tex etex latex pdftex pdflatex xetex xelatex luatex lualatex "
    "luahbtex dvips dvipng dvisvgm dvipdfm dvipdfmx".split()
)


def _is_off(value: Any) -> bool:
    return value is None or (isinstance(value, (bool, int, str)) and not value)


def _message(setting: str) -> str:
    return (
        f"This figure asks for LaTeX text (setting '{setting}'), which is not "
        "available here. Remove that setting, or draw the figure on your own "
        "computer. Formulas such as $x^2$ work without it."
    )


def _tex_setting(path: str) -> bool:
    name = path.casefold()
    return (
        name == "usetex"
        or name.endswith(".usetex")
        or name.startswith("pgf.")
        or ".pgf." in name
        or name.startswith("text.latex")
        or ".text.latex" in name
    )


def _refuse_setting(name: str, value: Any) -> None:
    if _is_off(value):
        return
    if _tex_setting(name):
        raise HostRefusal(_message(name))
    if name.rsplit(".", 1)[-1].casefold() == "fname":
        raise HostRefusal(
            f"This figure names a font by its file (setting '{name}'). "
            "Name the font family instead, for example 'DejaVu Sans'."
        )


def check_offered(*given: Any) -> None:
    """Refuse settings a host does not offer; a no-op outside a host.

    Mappings and sequences are searched to any depth (numeric arrays are
    skipped), and nested keys are read as dotted names, so
    ``{"text": {"usetex": true}}`` and ``{"text.usetex": true}`` are the same.
    A setting that is switched off is fine.
    """
    if not is_hosted():
        return
    seen = set()
    todo = [("", node) for node in given]
    while todo:
        path, node = todo.pop()
        if isinstance(node, dict):
            if id(node) in seen:
                continue
            seen.add(id(node))
            for key, value in node.items():
                name = f"{path}.{key}" if path else str(key)
                if not isinstance(value, dict):
                    _refuse_setting(name, value)
                todo.append((name, value))
        elif isinstance(node, (list, tuple)):
            if id(node) in seen:
                continue
            seen.add(id(node))
            todo.extend((path, item) for item in node)
        elif hasattr(node, "__dataclass_fields__"):
            todo.append((path, vars(node)))


class _TexAwareSubprocess:
    """The ``subprocess`` module as matplotlib's TeX code sees it."""

    def __getattr__(self, name):
        return getattr(subprocess, name)

    @staticmethod
    def _limits(command, kwargs):
        program = command if isinstance(command, (str, os.PathLike)) else command[0]
        stem = os.path.basename(os.fspath(program)).lower().removesuffix(".exe")
        if stem not in TEX_PROGRAMS:
            return kwargs
        if is_hosted():
            raise HostRefusal(_message("usetex"))
        env = kwargs.get("env")
        return {**kwargs, "env": {**(os.environ if env is None else env), **TEX_LIMITS}}

    def run(self, command, *args, **kwargs):
        return subprocess.run(command, *args, **self._limits(command, kwargs))

    def check_output(self, command, *args, **kwargs):
        return subprocess.check_output(command, *args, **self._limits(command, kwargs))

    def Popen(self, command, *args, **kwargs):  # noqa: N802 - subprocess's name
        return subprocess.Popen(command, *args, **self._limits(command, kwargs))


_SUBPROCESS = _TexAwareSubprocess()


def guard_tex() -> None:
    """Put :data:`TEX_LIMITS` and the host rule on every TeX run of matplotlib.

    Replaces the name ``subprocess`` inside the four matplotlib modules that
    start TeX programs; no other code sees a difference. Safe to call again.
    """
    from matplotlib import cbook, dviread, texmanager
    from matplotlib.backends import backend_pgf

    for module in (cbook, dviread, texmanager, backend_pgf):
        module.subprocess = _SUBPROCESS


__all__ = ["TEX_LIMITS", "TEX_PROGRAMS", "check_offered", "guard_tex"]

# EOF
