#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recipe YAML writer settings and the SOURCE_DATE_EPOCH content id.

Under ``SOURCE_DATE_EPOCH`` an auto-generated figure id would be the only
random line left in a recipe. ``assign_content_id`` replaces it with a hash
of the recipe itself (id blanked), its file name and the data files it
references, so the same figure always gets the same id and two different
figures get different ids. A given id (set by the user or loaded from a
recipe) is never touched, and nothing changes when the variable is unset.
"""

import io
from pathlib import Path
from typing import Any, Dict, Iterator, List

from ruamel.yaml import YAML

from .._utils._reproducible import content_figure_id, is_reproducible


def recipe_yaml() -> YAML:
    """The ruamel YAML instance every recipe is written with."""
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def _data_refs(node: Any) -> Iterator[str]:
    """Every string stored under a ``data`` key, in document order."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "data" and isinstance(value, str):
                yield value
            else:
                yield from _data_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _data_refs(item)


def _referenced_files(data: Dict[str, Any], base: Path) -> List[Path]:
    seen, files = set(), []
    for ref in _data_refs(data):
        candidate = base / ref
        if ref not in seen and candidate.is_file():
            seen.add(ref)
            files.append(candidate)
    return files


def assign_content_id(record: Any, data: Dict[str, Any], path: Path) -> None:
    """Under SOURCE_DATE_EPOCH, give an auto-id record a content-derived id.

    Updates both the serialized ``data`` and the in-memory ``record`` so the
    figure in memory and the recipe on disk agree.
    """
    if not getattr(record, "id_is_auto", False) or not is_reproducible():
        return
    blanked = dict(data)
    blanked["id"] = ""
    buf = io.StringIO()
    buf.write(f"{path.name}\n")
    recipe_yaml().dump(blanked, buf)
    new_id = content_figure_id(buf.getvalue(), _referenced_files(data, path.parent))
    data["id"] = new_id
    record.id = new_id
    record.auto_id = new_id


__all__ = ["assign_content_id", "recipe_yaml"]
