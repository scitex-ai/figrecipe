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

import functools
import subprocess
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any, Dict, Optional, Tuple

from ._graph_stack import stack_nodes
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
_PAD_MM, _GAP_MM, _MARGIN_MM = 5.0, 10.0, 15.0
_MIN_WIDTH_MM, _MAX_WIDTH_MM = 32.0, 84.0
_PORT_SPAN = 0.6  # share of a box side over which fan-in/fan-out edges spread
_MM_PER_INCH = 25.4
_MM_PER_PT = _MM_PER_INCH / 72.0


def _escape(text: Any) -> str:
    """Matplotlib text without mathtext (a ``$`` pair would parse as TeX)."""
    return str(text).replace("$", r"\$")


def _text_mm(text: str, size_pt: float, weight: str, family) -> float:
    """Rendered width (mm) of one line in the diagram font (measured, not guessed)."""
    chain = tuple(family) if isinstance(family, (list, tuple)) else family
    return _measured_mm(text, size_pt, weight, chain)


@functools.lru_cache(maxsize=65536)
def _measured_mm(text: str, size_pt: float, weight: str, family) -> float:
    """Memoised measurement: graphs repeat the same titles, paths and hashes."""
    width_pt, _h, _d = _text_to_path().get_text_width_height_descent(
        text, _font(family, size_pt, weight), ismath=False
    )
    return width_pt * _MM_PER_PT


@functools.lru_cache(maxsize=None)
def _text_to_path():
    from matplotlib.textpath import TextToPath

    return TextToPath()


@functools.lru_cache(maxsize=64)
def _font(family, size_pt: float, weight: str):
    from matplotlib.font_manager import FontProperties

    chain = list(family) if isinstance(family, tuple) else family
    return FontProperties(family=chain, size=size_pt, weight=weight)


def _fit(text: Any, size_pt: float, weight: str, family, max_mm: float) -> str:
    """``text`` if it fits ``max_mm``, else its tail behind "…" (paths end in the name).

    Keeps the longest tail that fits. Dropping leading characters never
    widens a line, so the cut point is bisected: O(log n) measurements
    instead of one per dropped character (a graph with hundreds of long
    input paths took minutes per drawing).
    """
    text = _escape(text)
    if _text_mm(text, size_pt, weight, family) <= max_mm:
        return text
    # cut = how many leading chars to drop; at least one char always stays.
    hi = max(0, len(text) - 1)
    lo = min(1, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        if _text_mm("…" + text[mid:], size_pt, weight, family) <= max_mm:
            hi = mid
        else:
            lo = mid + 1
    return "…" + text[lo:]


def _box_height(n_lines: int) -> float:
    """Box height (mm) for a title, a subtitle and ``n_lines`` detail lines."""
    return 8.0 + 5.0 * (2 + n_lines)


def _fit_labels(nodes: Sequence[Mapping[str, Any]]):
    """Each node's (title, subtitle, lines) fitted to the widest box, and the box size.

    One size for every box (uniform boxes read as a grid), wide enough for the
    longest fitted line as actually rendered: title in the node font, bold;
    subtitle and lines in the detail font. The height fits the node with the
    most lines (the ``dot`` layout gives each node its own height instead).
    """
    from .._shared._styles_native import resolve_font_config

    font = resolve_font_config()
    family = font["family_chain"]
    inner = _MAX_WIDTH_MM - 2 * _PAD_MM
    title_pt, detail_pt = font["node_size"], font["edge_label_size"]
    fitted = {}
    widest = 0.0
    for node in nodes:
        title = _fit(node.get("title", ""), title_pt, "bold", family, inner)
        subtitle = (
            _fit(node["subtitle"], detail_pt, "normal", family, inner)
            if node.get("subtitle")
            else None
        )
        lines = [
            _fit(line, detail_pt, "normal", family, inner)
            for line in node.get("lines") or ()
        ]
        widest = max(
            [widest, _text_mm(title, title_pt, "bold", family)]
            + [
                _text_mm(t, detail_pt, "normal", family)
                for t in ([subtitle] if subtitle else []) + lines
            ]
        )
        fitted[str(node["id"])] = (title, subtitle, lines)
    width = min(max(widest + 2 * _PAD_MM, _MIN_WIDTH_MM), _MAX_WIDTH_MM)
    lines = max((len(n.get("lines") or ()) for n in nodes), default=0)
    return fitted, (width, _box_height(lines))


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


def _spread_ports(diagram) -> None:
    """Edges sharing a box side meet it at spaced points, not one midpoint.

    Ordered by the far end's height, so a column fanning into one box (or one
    box fanning out to a column) draws without crossings, and every arrow
    visibly starts at its own box.
    """
    positions = diagram._positions
    for end, far, attr in (
        ("target", "source", "target_dy"),
        ("source", "target", "source_dy"),
    ):
        groups: Dict[str, list] = defaultdict(list)
        for arrow in diagram._arrows:
            if arrow.source in positions and arrow.target in positions:
                groups[getattr(arrow, end)].append(arrow)
        for node_id, arrows in groups.items():
            if len(arrows) < 2:
                continue
            arrows.sort(key=lambda a: -positions[getattr(a, far)].y_mm)
            span = positions[node_id].height_mm * _PORT_SPAN
            step = span / (len(arrows) - 1)
            for i, arrow in enumerate(arrows):
                setattr(arrow, attr, span / 2 - i * step)


def _dot_available() -> bool:
    from .._graphviz._render import _check_graphviz

    return _check_graphviz()


def _dot_positions(
    ids, edges, box, heights=None
) -> Tuple[Dict[str, Tuple[float, float]], float, float]:
    """Node centres (mm, y up) and canvas size from ``dot -Tplain``.

    ``heights`` (mm per node id) overrides the box height node by node.
    """
    from ..._host._programs import check_program

    check_program("dot")
    heights = heights or {}
    w_in, h_in = box[0] / _MM_PER_INCH, box[1] / _MM_PER_INCH
    lines = [
        "digraph G {",
        "rankdir=LR; nodesep=0.3; ranksep=0.5;",
        f'node [shape=box, fixedsize=true, width={w_in:.3f}, height={h_in:.3f}, label=""];',
    ]
    index = {node_id: f"n{i}" for i, node_id in enumerate(ids)}
    lines += [
        f"{index[i]} [height={heights[i] / _MM_PER_INCH:.3f}];"
        if i in heights
        else f"{index[i]};"
        for i in ids
    ]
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
    stack_min: int = 2,
    text_as: str = "text",
) -> DiagramSVG:
    """Draw a directed graph left to right; returns SVG + node boxes.

    Parameters
    ----------
    nodes
        ``{"id", "title", "subtitle"?, "lines"?, "shape"?, "state"?,
        "stack"?, "kind"?}``; ``state`` is a key of :data:`GRAPH_STATES` (colours),
        ``shape`` one of rounded/box/stadium/cylinder/document/file.
        ``stack`` is a grouping label (a parent directory or a file-name
        pattern) and ``kind`` the node's role: sibling nodes with the same
        label, kind, state and shape and an identical edge signature are
        drawn as one box listing them, e.g. ``data/raw/*.csv (12)`` (see
        :mod:`._graph_stack`).
    edges
        ``{"source", "target", "label"?}``.
    layout
        ``"auto"`` (Graphviz ``dot`` when installed, else ``"layered"``),
        ``"dot"`` or ``"layered"``.
    validate, margin_mm
        As :meth:`Diagram.to_svg` (validation off by default: the layout is
        computed, not hand-placed).
    stack_min
        Smallest group of stackable nodes drawn as one box; below 2 never
        stacks. The result's ``stacks`` maps each stacked box id to the ids
        of the nodes it stands for (``boxes`` has the stacked box only).
    text_as
        ``"text"`` (default): SVG ``<text>``, small and selectable;
        ``"path"``: glyph outlines (see :meth:`Diagram.to_svg`).
    """
    from ._core import Diagram

    if layout not in {"auto", "dot", "layered"}:
        raise ValueError(f"layout must be 'auto', 'dot' or 'layered', got {layout!r}")
    use_dot = layout == "dot" or (layout == "auto" and _dot_available())
    nodes, edges, stacks = stack_nodes(nodes, edges, min_size=stack_min)
    ids = [str(n["id"]) for n in nodes]
    pairs = [(str(e["source"]), str(e["target"])) for e in edges]
    fitted, box = _fit_labels(nodes)
    heights = {
        node_id: _box_height(len(lines)) for node_id, (_t, _s, lines) in fitted.items()
    }

    if use_dot:
        positions, width, height = _dot_positions(ids, pairs, box, heights)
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
            place = dict(
                x_mm=x, y_mm=y, width_mm=box[0], height_mm=heights[str(node["id"])]
            )
        diagram.add_box(
            str(node["id"]),
            fitted[str(node["id"])][0],
            subtitle=fitted[str(node["id"])][1],
            content=fitted[str(node["id"])][2],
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
            label=_escape(edge["label"]) if edge.get("label") else None,
        )
    if not use_dot:
        diagram.auto_layout(layout="lr", box_size_mm=box)
    _spread_ports(diagram)
    drawn = diagram.to_svg(validate=validate, margin_mm=margin_mm, text_as=text_as)
    return replace(drawn, stacks=stacks)


# EOF
