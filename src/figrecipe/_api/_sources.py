#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/figrecipe/_api/_sources.py

"""Where the numbers of a figure come from, written by the program.

An assistant that draws a figure can forget the source line, or write a wrong
one. So the line is made here from the origin recorded beside each project file
(:func:`scitex_sdk.origins.origin_of`). A file without one gets no line: a wrong
source under a figure is worse than none, and the caller is told instead.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, List, Mapping, Optional

__all__ = ["Sources", "find_sources", "sources_of_panels", "wrap_to_width"]

NONE_NAMED = (
    "none named; if these numbers come from a file of the project, "
    "call again with source_files"
)
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
_LABELLED = re.compile(r"\s*(出典|出所|資料|sources?)\s*[:：]", re.IGNORECASE)


@dataclass
class Sources:
    """The project files behind a figure and what is recorded about them."""

    #: ``{"file": ..., "text": ...}`` of every file with a recorded origin.
    found: List[dict] = field(default_factory=list)
    #: Files without a recorded origin.
    unknown: List[str] = field(default_factory=list)
    #: Names that are no file of the project.
    missing: List[str] = field(default_factory=list)

    @property
    def line(self) -> str:
        """The line under the figure, or nothing."""
        texts = list(dict.fromkeys(entry["text"] for entry in self.found))
        if not texts:
            return ""
        japanese = any(_CJK.search(text) for text in texts)
        joined = ("、" if japanese else "; ").join(texts)
        if _LABELLED.match(joined):
            return joined
        return f"出典：{joined}" if japanese else f"Source: {joined}"

    @property
    def report(self) -> str:
        """What the caller is told: it cannot see the figure."""
        said = []
        if self.line:
            said.append(f"drawn under the figure: {self.line}")
        if self.unknown:
            said.append(
                "no origin is recorded for "
                + ", ".join(self.unknown)
                + ", so none is drawn for it; do not make one up"
            )
        if self.missing:
            said.append("not a file of this project: " + ", ".join(self.missing))
        return ". ".join(said) or NONE_NAMED


def find_sources(files: Iterable[str], root: Optional[Path] = None) -> Sources:
    """Look up the recorded origin of each project file.

    *root* is the project's folder; by default the current one, where the tools
    of a project run. A name may be absolute when it lies below it.
    """
    from scitex_sdk.host import AccessError
    from scitex_sdk.origins import origin_of

    root = Path(root or Path.cwd()).resolve()
    sources = Sources()
    for name in dict.fromkeys(str(file) for file in files if file):
        path = Path(name)
        try:
            inside = path.relative_to(root) if path.is_absolute() else path
            origin = origin_of(root, inside.as_posix())
        except (AccessError, OSError, ValueError):
            sources.missing.append(name)
            continue
        if origin is None:
            sources.unknown.append(name)
        else:
            sources.found.append({"file": inside.as_posix(), "text": origin.text})
    return sources


def sources_of_panels(
    panels: Iterable[str] | Mapping[str, Mapping[str, Any]],
) -> Sources:
    """What the recipes of the panels of a composed figure say, each file once.

    A panel may be named by its image: its recipe lies beside it. A layout
    keyed by placement names can also supply the source path in each spec.
    """
    import yaml

    from .._utils._bundle import find_companion_recipe

    sources = Sources()
    seen = set()
    names = (
        (spec.get("source", key) for key, spec in panels.items())
        if isinstance(panels, Mapping)
        else panels
    )
    for name in dict.fromkeys(names):
        recipe = Path(name)
        if recipe.suffix.lower() not in (".yaml", ".yml"):
            recipe = find_companion_recipe(recipe)
        if recipe is None or not recipe.is_file():
            sources.unknown.append(str(name))
            continue
        data = yaml.safe_load(recipe.read_text(encoding="utf-8")) or {}
        entries = (data.get("metadata") or {}).get("sources") or []
        if not entries:
            sources.unknown.append(str(name))
        for entry in entries:
            if (key := (entry["file"], entry["text"])) not in seen:
                seen.add(key)
                sources.found.append({"file": entry["file"], "text": entry["text"]})
    return sources


def _em(text: str) -> float:
    """About how wide the text is, in units of its font size."""
    return sum(1.0 if unicodedata.east_asian_width(c) in "WFA" else 0.55 for c in text)


def wrap_to_width(text: str, width_pt: float, fontsize: float) -> str:
    """Break the text into lines that fit: words stay whole, Japanese breaks anywhere."""
    limit = max(width_pt / fontsize, 8.0)
    lines, line = [], ""
    for piece in re.findall(r"[\x21-\x7e]+|\s+|.", text):
        while _em(piece) > limit:  # one word longer than a line, e.g. an address
            cut = max(1, int(limit / 0.55) - 1)
            lines.extend(filter(None, [line.rstrip(), piece[:cut]]))
            line, piece = "", piece[cut:]
        if line and _em(line + piece.rstrip()) > limit:
            lines.append(line.rstrip())
            line = ""
        line += piece if line else piece.lstrip()
    return "\n".join([*lines, line.rstrip()] if line.strip() else lines)


# EOF
