#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stack sibling nodes of a graph into one box (see :func:`stack_nodes`).

A provenance graph often connects many sibling nodes to the same places: a
run reading twelve ``data/raw/*.csv``, writing five ``figures/*.png``, or
handing a directory of intermediate files to the next run. Each is drawn as
its own box with its own arrow, yet together they say one thing, so they are
drawn as one box: ``data/raw/*.csv (12)``, listing the first few members.

The rule is general and deterministic. It knows nothing about file types or
directory names and uses only what the caller supplied:

* a node takes part only when it carries a ``stack`` key (the caller's
  grouping label: a shared parent directory, or a file-name pattern);
* nodes stack together when they share that key, the same ``kind`` (role,
  e.g. input/output), ``state`` and ``shape``, and an identical edge
  signature: the same sources (with the same labels) into them and the same
  targets out of them;
* a group of at least ``min_size`` nodes becomes one node; smaller groups
  are drawn as they are.

So stacking never merges nodes that the graph connects differently, and a
stacked drawing has the same paths as the unstacked one.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any, Dict, List, Tuple

__all__ = ["STACK_PREFIX", "stack_nodes"]

#: Id prefix of a stacked node (followed by its first member's id).
STACK_PREFIX = "stack:"

#: Member names listed in a stacked box before "+N more".
_MAX_LISTED = 4


def _edge_pattern(node_id: str, edges: Sequence[Mapping[str, Any]]):
    ins = frozenset(
        (str(e["source"]), e.get("label") or "")
        for e in edges
        if str(e["target"]) == node_id
    )
    outs = frozenset(
        (str(e["target"]), e.get("label") or "")
        for e in edges
        if str(e["source"]) == node_id
    )
    return ins, outs


def _common_lead(texts: List[str], sep: str = " · ") -> str:
    """The leading ``sep``-separated fields all *texts* share."""
    fields = [t.split(sep) for t in texts]
    shared: List[str] = []
    for column in zip(*fields):
        if len(set(column)) != 1:
            break
        shared.append(column[0])
    return sep.join(shared)


def _member_name(title: str, key: str) -> str:
    """A member's title without the shared stack key in front."""
    title = str(title)
    return title[len(key) :] if key and title.startswith(key) else title


def _stack_title(key: str, names: List[str]) -> str:
    """``<key>*<suffix> (<n>)``: ``data/raw/*.csv (12)``, or ``out/* (3)``.

    The suffix appears only when every member shares it; a key that already
    holds a ``*`` is used as the pattern it is.
    """
    suffixes = {PurePosixPath(n).suffix for n in names}
    suffix = next(iter(suffixes)) if len(suffixes) == 1 else ""
    pattern = key if "*" in key else f"{key}*{suffix}"
    return f"{pattern} ({len(names)})"


def _stacked_node(key: str, members: List[Mapping[str, Any]]) -> Dict[str, Any]:
    names = [_member_name(m.get("title", ""), key) for m in members]
    listed = names[:_MAX_LISTED]
    if len(names) > _MAX_LISTED:
        listed.append(f"+{len(names) - _MAX_LISTED} more")
    subtitles = [str(m["subtitle"]) for m in members if m.get("subtitle")]
    subtitle = _common_lead(subtitles) if len(subtitles) == len(members) else ""
    first = members[0]
    return {
        "id": f"{STACK_PREFIX}{first['id']}",
        "title": _stack_title(key, names),
        "kind": first.get("kind"),
        "subtitle": subtitle or None,
        "lines": listed,
        "shape": first.get("shape"),
        "state": first.get("state"),
    }


def stack_nodes(
    nodes: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    *,
    min_size: int = 2,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, List[str]]]:
    """``(nodes, edges, stacks)`` with sibling nodes stacked (module docstring).

    ``stacks`` maps each stacked node's id to its members' ids, in input
    order. ``min_size`` below 2 disables stacking.
    """
    nodes = [dict(n) for n in nodes]
    edges = [dict(e) for e in edges]
    if min_size < 2:
        return nodes, edges, {}
    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        key = node.get("stack")
        if key:
            node_id = str(node["id"])
            ins, outs = _edge_pattern(node_id, edges)
            role = (str(key), node.get("kind"), node.get("state"), node.get("shape"))
            groups[(*role, ins, outs)].append(node)

    member_of: Dict[str, str] = {}
    stacked: Dict[str, Dict[str, Any]] = {}
    stacks: Dict[str, List[str]] = {}
    for (key, *_rest), members in groups.items():
        if len(members) < min_size:
            continue
        node = _stacked_node(key, members)
        stacked[str(members[0]["id"])] = node
        stacks[node["id"]] = [str(m["id"]) for m in members]
        for m in members:
            member_of[str(m["id"])] = node["id"]

    out_nodes: List[Dict[str, Any]] = []
    for node in nodes:
        node_id = str(node["id"])
        if node_id in stacked:
            out_nodes.append(stacked[node_id])
        elif node_id not in member_of:
            out_nodes.append(node)

    out_edges: List[Dict[str, Any]] = []
    seen = set()
    for edge in edges:
        source = member_of.get(str(edge["source"]), str(edge["source"]))
        target = member_of.get(str(edge["target"]), str(edge["target"]))
        ident = (source, target, edge.get("label") or "")
        if ident in seen:
            continue
        seen.add(ident)
        out_edges.append({**edge, "source": source, "target": target})
    return out_nodes, out_edges, stacks


# EOF
