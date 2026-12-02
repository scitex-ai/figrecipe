#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Directed graphs (nodes + edges) to web SVG: figrecipe's graph renderer.

Other packages hand over graph *data* (e.g. scitex-clew's claim provenance
graphs) and get back a :class:`DiagramSVG`: SVG text plus every node's box in
SVG units, drawn with figrecipe's diagram styling. Layout:

* ``"dot"``  — Graphviz ``dot`` (the system binary) places the nodes;
* ``"layered"`` — figrecipe's own layered left-to-right layout;
* ``"auto"`` (default) — ``dot`` when the binary is on PATH, else layered.

Graphviz is an optional system dependency of figrecipe only (install it
with your OS package manager); callers never need it.
"""

from __future__ import annotations

import subprocess
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any, Dict, Optional, Tuple

from ._svg import DiagramSVG

__all__ = ["GRAPH_STATES", "render_graph"]

#: state -> (fill, border). Provenance/verification states of a graph node;
#: failing nodes must also say so in text (never colour alone).
GRAPH_STATES: Dict[str, Tuple[str, str]] = {
    "run": ("#e3f1fa", "#005a8c"),
    "file": ("#f6f8fa", "#57606a"),
    "author_source": ("#e0f2ee", "#258773"),
    "supported": ("#e6f4ea", "#2ea043"),
    "not_supported": ("#fde6d8", "#b34700"),
    "not_checkable": ("#fdf0c8", "#7a5400"),
    "no_evidence_graph": ("#ececec", "#4d4d4d"),
    "registered": ("#ececec", "#4d4d4d"),
    "failing": ("#ffd9c2", "#9e3a00"),
}

_SHAPES = {"rounded", "box", "stadium", "cylinder", "document", "file"}
_MAX_CHARS = 44
_MM_PER_CHAR = 1.8  # bold box-title glyph advance at the diagram font size
_PAD_MM, _GAP_MM, _MARGIN_MM = 5.0, 10.0, 15.0
_MM_PER_INCH = 25.4


def _plain(text: Any) -> str:
    """Matplotlib text without mathtext (a ``$`` pair would parse as TeX)."""
    text = str(text)
    text = text if len(text) <= _MAX_CHARS else "…" + text[-(_MAX_CHARS - 1) :]
    return text.replace("$", r"\$")


def _box_size(nodes: Sequence[Mapping[str, Any]]) -> Tuple[float, float]:
    """One box size (mm) fitting the longest line; uniform boxes read as a grid."""
    longest = max(
        (
            len(_plain(t))
            for n in nodes
            for t in (n.get("title", ""), n.get("subtitle") or "")
        ),
        default=8,
    )
    width = min(max(longest * _MM_PER_CHAR + 2 * _PAD_MM, 32.0), 84.0)
    rows = 2 + max((len(n.get("lines") or ()) for n in nodes), default=0)
    return width, 8.0 + 5.0 * rows


def _layered_canvas(ids, edges, box) -> Tuple[float, float]:
    """Canvas (mm) sized to the layer/row counts so auto_layout need not stretch it."""
    from ._layout import _compute_layers

    layers, _groups = _compute_layers(list(ids), list(edges), None)
    per_layer = Counter(layers.values())
    cols, rows = len(per_layer) or 1, max(per_layer.values(), default=1)
    return (
        cols * box[0] + (cols - 1) * _GAP_MM + 2 * _MARGIN_MM,
        rows * box[1] + (rows - 1) * _GAP_MM + 2 * _MARGIN_MM,
    )


def _dot_available() -> bool:
    from .._graphviz._render import _check_graphviz

    return _check_graphviz()


def _dot_positions(
    ids, edges, box
) -> Tuple[Dict[str, Tuple[float, float]], float, float]:
    """Node centres (mm, y up) and canvas size from ``dot -Tplain``."""
    w_in, h_in = box[0] / _MM_PER_INCH, box[1] / _MM_PER_INCH
    lines = [
        "digraph G {",
        "rankdir=LR; nodesep=0.3; ranksep=0.5;",
        f'node [shape=box, fixedsize=true, width={w_in:.3f}, height={h_in:.3f}, label=""];',
    ]
    index = {node_id: f"n{i}" for i, node_id in enumerate(ids)}
    lines += [f"{index[i]};" for i in ids]
    lines += [
        f"{index[s]} -> {index[t]};" for s, t in edges if s in index and t in index
    ]
    lines.append("}")
    plain = subprocess.run(
        ["dot", "-Tplain"],
        input="\n".join(lines),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    back = {v: k for k, v in index.items()}
    positions: Dict[str, Tuple[float, float]] = {}
    width = height = 0.0
    for row in plain.splitlines():
        parts = row.split()
        if parts and parts[0] == "graph":
            width, height = (
                float(parts[2]) * _MM_PER_INCH,
                float(parts[3]) * _MM_PER_INCH,
            )
        elif parts and parts[0] == "node":
            positions[back[parts[1]]] = (
                float(parts[2]) * _MM_PER_INCH + _MARGIN_MM,
                float(parts[3]) * _MM_PER_INCH + _MARGIN_MM,
            )
    return positions, width + 2 * _MARGIN_MM, height + 2 * _MARGIN_MM


def render_graph(
    nodes: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    *,
    layout: str = "auto",
    validate: bool = False,
    margin_mm: float = 2.0,
) -> DiagramSVG:
    """Draw a directed graph left to right; returns SVG + node boxes.

    Parameters
    ----------
    nodes
        ``{"id", "title", "subtitle"?, "lines"?, "shape"?, "state"?}``;
        ``state`` is a key of :data:`GRAPH_STATES` (colours), ``shape`` one of
        rounded/box/stadium/cylinder/document/file.
    edges
        ``{"source", "target", "label"?}``.
    layout
        ``"auto"`` (Graphviz ``dot`` when installed, else ``"layered"``),
        ``"dot"`` or ``"layered"``.
    validate, margin_mm
        As :meth:`Diagram.to_svg` (validation off by default: the layout is
        computed, not hand-placed).
    """
    from ._core import Diagram

    if layout not in {"auto", "dot", "layered"}:
        raise ValueError(f"layout must be 'auto', 'dot' or 'layered', got {layout!r}")
    use_dot = layout == "dot" or (layout == "auto" and _dot_available())
    ids = [str(n["id"]) for n in nodes]
    pairs = [(str(e["source"]), str(e["target"])) for e in edges]
    box = _box_size(nodes)

    if use_dot:
        positions, width, height = _dot_positions(ids, pairs, box)
    else:
        width, height = _layered_canvas(ids, pairs, box)
        positions = {}
    diagram = Diagram(width_mm=width, height_mm=height)
    for node in nodes:
        fill, border = GRAPH_STATES.get(
            node.get("state") or "file", GRAPH_STATES["file"]
        )
        shape = node.get("shape") or "rounded"
        place: Dict[str, Optional[float]] = {}
        if use_dot:
            x, y = positions[str(node["id"])]
            place = dict(x_mm=x, y_mm=y, width_mm=box[0], height_mm=box[1])
        diagram.add_box(
            str(node["id"]),
            _plain(node.get("title", "")),
            subtitle=_plain(node["subtitle"]) if node.get("subtitle") else None,
            content=[_plain(line) for line in node.get("lines") or ()],
            shape=shape if shape in _SHAPES else "rounded",
            fill_color=fill,
            border_color=border,
            **place,
        )
    for edge in edges:
        diagram.add_arrow(
            str(edge["source"]),
            str(edge["target"]),
            # Left-to-right ranks: leave right, enter left, so a tall column
            # fans in without arrows crossing boxes.
            source_anchor="right",
            target_anchor="left",
            label=_plain(edge["label"]) if edge.get("label") else None,
        )
    if not use_dot:
        diagram.auto_layout(layout="lr", box_size_mm=box)
    return diagram.to_svg(validate=validate, margin_mm=margin_mm)


# EOF
