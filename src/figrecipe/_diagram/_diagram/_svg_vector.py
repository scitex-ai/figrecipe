#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Draw SVG icon artwork as Matplotlib vector paths.

Covers the subset that icon sets use: ``path``, ``rect``, ``circle``,
``ellipse``, ``line``, ``polyline`` and ``polygon`` inside ``g`` groups, with
SVG transforms, solid fills and strokes (width, caps, joins), opacity,
``currentColor``, inline ``style`` declarations and one ``clip-path`` level
pointing at a shape-only ``<clipPath>``. Anything else that changes the picture
(gradients, ``<use>``, masks, filters, CSS ``<style>``, text, nested clips,
embedded images, dashes, even-odd fills) raises :class:`UnsupportedSVGError`
so the caller can fall back loudly instead of drawing something wrong.
"""

import math
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

_SVG_NS = "http://www.w3.org/2000/svg"
_SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
_SKIPPED = {"title", "desc", "metadata", "defs", "clipPath"}
_UNSUPPORTED_PROPS = {
    "mask",
    "filter",
    "marker-start",
    "marker-mid",
    "marker-end",
}
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


class UnsupportedSVGError(ValueError):
    """The SVG uses a feature this vector renderer cannot reproduce."""


@dataclass
class VectorShape:
    """One filled and/or stroked outline in SVG user coordinates."""

    vertices: list
    codes: list
    fill: Optional[tuple]
    stroke: Optional[tuple]
    stroke_width: float
    capstyle: str
    joinstyle: str
    clip: Optional[tuple] = None  # (vertices, codes) in the same coordinates


def _local(tag: str) -> Tuple[Optional[str], str]:
    if tag.startswith("{"):
        ns, name = tag[1:].split("}", 1)
        return ns, name
    return None, tag


def _style(node) -> dict:
    props = {}
    for key, value in node.attrib.items():
        ns, name = _local(key)
        if ns is None:
            props[name] = value.strip()
    for item in node.attrib.get("style", "").split(";"):
        if ":" in item:
            key, value = item.split(":", 1)
            props[key.strip()] = value.strip()
    return props


def _number(value: str, what: str) -> float:
    match = re.fullmatch(
        r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)(px)?\s*", value
    )
    if match is None:
        raise UnsupportedSVGError(f"unsupported {what} value {value!r}")
    return float(match.group(1))


def _numbers(value: str) -> List[float]:
    return [float(v) for v in _NUMBER.findall(value)]


def _parse_transform(value: str):
    from matplotlib.transforms import Affine2D

    result = Affine2D()
    items = re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", value)
    if not items and value.strip():
        raise UnsupportedSVGError(f"unsupported transform {value!r}")
    # "A B" means A(B(p)): apply the rightmost first.
    for name, args in reversed(items):
        a = _numbers(args)
        step = Affine2D()
        if name == "matrix" and len(a) == 6:
            step = Affine2D.from_values(*a)
        elif name == "translate" and len(a) in (1, 2):
            step.translate(a[0], a[1] if len(a) == 2 else 0.0)
        elif name == "scale" and len(a) in (1, 2):
            step.scale(a[0], a[1] if len(a) == 2 else a[0])
        elif name == "rotate" and len(a) in (1, 3):
            centre = (a[1], a[2]) if len(a) == 3 else (0.0, 0.0)
            step.rotate_deg_around(centre[0], centre[1], a[0])
        elif name == "skewX" and len(a) == 1:
            step.skew_deg(a[0], 0)
        elif name == "skewY" and len(a) == 1:
            step.skew_deg(0, a[0])
        else:
            raise UnsupportedSVGError(f"unsupported transform {name}({args})")
        result = result + step
    return result


def _paint(value: str, current: tuple, opacity: float) -> Optional[tuple]:
    from matplotlib.colors import to_rgba

    value = value.strip()
    if value == "none":
        return None
    if value.startswith("url("):
        raise UnsupportedSVGError(f"paint server {value!r} (gradient/pattern)")
    if value == "currentColor":
        rgba = current
    else:
        match = re.fullmatch(r"rgb\(\s*([^)]*)\)", value)
        try:
            if match:
                parts = [p.strip() for p in match.group(1).split(",")]
                channels = [
                    float(p[:-1]) / 100 if p.endswith("%") else float(p) / 255
                    for p in parts
                ]
                rgba = (*channels, 1.0)
            else:
                rgba = to_rgba(value)
        except ValueError as exc:
            raise UnsupportedSVGError(f"unsupported colour {value!r}") from exc
    return (*rgba[:3], rgba[3] * opacity)


def _shape_d(name: str, p: dict) -> str:
    def num(key, default=0.0):
        return _number(p[key], key) if key in p else default

    if name == "path":
        return p.get("d", "")
    if name == "rect":
        x, y, w, h = num("x"), num("y"), num("width"), num("height")
        rx = num("rx", -1.0)
        ry = num("ry", -1.0)
        rx, ry = (ry if rx < 0 else rx), (rx if ry < 0 else ry)
        rx, ry = max(0.0, min(rx, w / 2)), max(0.0, min(ry, h / 2))
        if w <= 0 or h <= 0:
            return ""
        if rx == 0 or ry == 0:
            return f"M{x},{y}H{x + w}V{y + h}H{x}Z"
        return (
            f"M{x + rx},{y}H{x + w - rx}A{rx},{ry} 0 0 1 {x + w},{y + ry}"
            f"V{y + h - ry}A{rx},{ry} 0 0 1 {x + w - rx},{y + h}"
            f"H{x + rx}A{rx},{ry} 0 0 1 {x},{y + h - ry}"
            f"V{y + ry}A{rx},{ry} 0 0 1 {x + rx},{y}Z"
        )
    if name in ("circle", "ellipse"):
        cx, cy = num("cx"), num("cy")
        rx = num("r") if name == "circle" else num("rx")
        ry = num("r") if name == "circle" else num("ry")
        if rx <= 0 or ry <= 0:
            return ""
        return (
            f"M{cx - rx},{cy}A{rx},{ry} 0 1 0 {cx + rx},{cy}"
            f"A{rx},{ry} 0 1 0 {cx - rx},{cy}Z"
        )
    if name == "line":
        return f"M{num('x1')},{num('y1')}L{num('x2')},{num('y2')}"
    pts = _numbers(p.get("points", ""))
    if len(pts) < 4:
        return ""
    pairs = [f"{pts[i]},{pts[i + 1]}" for i in range(0, len(pts) - 1, 2)]
    return "M" + "L".join(pairs) + ("Z" if name == "polygon" else "")


def _outline(d: str, transform):
    from fontTools.pens.basePen import BasePen
    from fontTools.svgLib.path import parse_path
    from matplotlib.path import Path

    class _Pen(BasePen):
        def __init__(self):
            super().__init__(None)
            self.vertices, self.codes = [], []

        def _moveTo(self, pt):
            self.vertices.append(pt)
            self.codes.append(Path.MOVETO)

        def _lineTo(self, pt):
            self.vertices.append(pt)
            self.codes.append(Path.LINETO)

        def _curveToOne(self, *pts):
            self.vertices.extend(pts)
            self.codes.extend([Path.CURVE4] * 3)

        def _qCurveToOne(self, *pts):
            self.vertices.extend(pts)
            self.codes.extend([Path.CURVE3] * 2)

        def _closePath(self):
            self.vertices.append(self.vertices[-1] if self.vertices else (0, 0))
            self.codes.append(Path.CLOSEPOLY)

    pen = _Pen()
    try:
        parse_path(d, pen)
    except Exception as exc:  # malformed path data
        raise UnsupportedSVGError(f"unparseable path data: {exc}") from exc
    if not pen.vertices:
        return None, None
    return [tuple(v) for v in transform.transform(pen.vertices)], pen.codes


_INHERITED = (
    "fill",
    "stroke",
    "stroke-width",
    "fill-opacity",
    "stroke-opacity",
    "stroke-linecap",
    "stroke-linejoin",
    "fill-rule",
    "color",
    "visibility",
)


def _clip_outline(clip_el, transform):
    """Union outline of a <clipPath>'s shapes, in the referencing user space."""
    if clip_el.attrib.get("clipPathUnits", "userSpaceOnUse") != "userSpaceOnUse":
        raise UnsupportedSVGError("clipPathUnits other than userSpaceOnUse")
    if "transform" in clip_el.attrib:
        transform = _parse_transform(clip_el.attrib["transform"]) + transform
    vertices, codes = [], []
    for child in clip_el:
        _ns, name = _local(child.tag) if isinstance(child.tag, str) else ("", "")
        if name in ("title", "desc"):
            continue
        if name not in _SHAPES or "clip-path" in child.attrib:
            raise UnsupportedSVGError(f"<{name}> inside <clipPath>")
        props = _style(child)
        t = transform
        if "transform" in props:
            t = _parse_transform(props["transform"]) + transform
        v, c = _outline(_shape_d(name, props), t)
        if v is not None:
            vertices.extend(v)
            codes.extend(c)
    if not vertices:
        raise UnsupportedSVGError("empty <clipPath>")
    return vertices, codes


def _walk(node, inherited, transform, opacity, shapes, current, clips=None, clip=None):
    ns, name = _local(node.tag) if isinstance(node.tag, str) else ("", "")
    if ns not in (None, _SVG_NS):
        return  # editor metadata in a foreign namespace (Inkscape, Sketch…)
    if name in _SKIPPED:
        return
    props = _style(node)
    if props.get("display") == "none":
        return
    for key in _UNSUPPORTED_PROPS & props.keys():
        if props[key] != "none":
            raise UnsupportedSVGError(f"{key} on <{name}>")
    dash = props.get("stroke-dasharray", "none")
    if dash != "none":
        raise UnsupportedSVGError("dashed strokes (stroke-dasharray)")
    if (
        props.get("fill-rule", inherited.get("fill-rule")) == "evenodd"
        and name in _SHAPES
    ):
        raise UnsupportedSVGError("even-odd fill rule")
    state = dict(inherited)
    state.update({k: props[k] for k in _INHERITED if k in props})
    if "color" in props:
        current = _paint(props["color"], current, 1.0)
    if "transform" in props:
        transform = _parse_transform(props["transform"]) + transform
    own_opacity = _number(props["opacity"], "opacity") if "opacity" in props else 1.0
    ref = props.get("clip-path", "none")
    if ref != "none":
        match = re.fullmatch(r"url\(\s*#([^)\s]+)\s*\)", ref)
        if match is None or match.group(1) not in (clips or {}):
            raise UnsupportedSVGError(f"clip-path {ref!r} on <{name}>")
        if clip is not None:
            raise UnsupportedSVGError("nested clip-paths")
        clip = _clip_outline(clips[match.group(1)], transform)

    if name in ("svg", "g", "a"):
        if (
            own_opacity < 1.0
            and sum(1 for el in node.iter() if _local(el.tag)[1] in _SHAPES) > 1
        ):
            raise UnsupportedSVGError("group opacity over overlapping shapes")
        for child in node:
            _walk(
                child,
                state,
                transform,
                opacity * own_opacity,
                shapes,
                current,
                clips,
                clip,
            )
        return
    if name not in _SHAPES:
        raise UnsupportedSVGError(f"<{name}> element")
    if state.get("visibility") in ("hidden", "collapse"):
        return
    alpha = opacity * own_opacity
    fill_op = _number(state.get("fill-opacity", "1"), "fill-opacity")
    stroke_op = _number(state.get("stroke-opacity", "1"), "stroke-opacity")
    fill = _paint(state.get("fill", "currentColor"), current, alpha * fill_op)
    if name in ("line", "polyline"):
        fill = None if name == "line" else fill
    stroke = _paint(state.get("stroke", "none"), current, alpha * stroke_op)
    if fill is None and stroke is None:
        return
    vertices, codes = _outline(_shape_d(name, props), transform)
    if vertices is None:
        return
    m = transform.get_matrix()
    scale = math.sqrt(abs(m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0]))
    shapes.append(
        VectorShape(
            vertices=vertices,
            codes=codes,
            fill=fill,
            stroke=stroke,
            stroke_width=_number(state.get("stroke-width", "1"), "stroke-width")
            * scale,
            capstyle={"square": "projecting"}.get(
                state.get("stroke-linecap", "butt"), state.get("stroke-linecap", "butt")
            ),
            joinstyle=state.get("stroke-linejoin", "miter")
            .replace("miter-clip", "miter")
            .replace("arcs", "miter"),
            clip=clip,
        )
    )


def parse_svg(
    svg: bytes, current_color
) -> Tuple[Tuple[float, float, float, float], List[VectorShape]]:
    """Parse SVG bytes into (viewBox, shapes); raise UnsupportedSVGError."""
    from xml.etree import ElementTree

    from matplotlib.colors import to_rgba
    from matplotlib.transforms import Affine2D

    try:
        root = ElementTree.fromstring(svg)
    except ElementTree.ParseError as exc:
        raise UnsupportedSVGError(f"invalid XML: {exc}") from exc
    if _local(root.tag)[1] != "svg":
        raise UnsupportedSVGError("root element is not <svg>")
    for el in root.iter():
        if isinstance(el.tag, str) and _local(el.tag)[1] in (
            "style",
            "use",
            "image",
            "text",
        ):
            if _local(el.tag)[0] in (None, _SVG_NS):
                raise UnsupportedSVGError(f"<{_local(el.tag)[1]}> element")
    if root.attrib.get("preserveAspectRatio", "xMidYMid meet").split()[0] not in (
        "xMidYMid",
    ):
        raise UnsupportedSVGError("non-centred preserveAspectRatio")
    if "viewBox" in root.attrib:
        box = _numbers(root.attrib["viewBox"])
        if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
            raise UnsupportedSVGError(f"invalid viewBox {root.attrib['viewBox']!r}")
    elif "width" in root.attrib and "height" in root.attrib:
        box = [
            0.0,
            0.0,
            _number(root.attrib["width"], "width"),
            _number(root.attrib["height"], "height"),
        ]
    else:
        raise UnsupportedSVGError("no viewBox and no width/height")
    shapes: List[VectorShape] = []
    clips = {
        el.attrib["id"]: el
        for el in root.iter()
        if isinstance(el.tag, str)
        and _local(el.tag)[1] == "clipPath"
        and "id" in el.attrib
    }
    _walk(root, {}, Affine2D(), 1.0, shapes, to_rgba(current_color), clips)
    if not shapes:
        raise UnsupportedSVGError("no drawable shapes")
    return tuple(box), shapes


def draw_svg_vector(ax, svg: bytes, cx, cy, width, height, current_color, alpha) -> int:
    """Draw ``svg`` centred on (cx, cy) within width x height data units.

    Returns the number of patches added. Raises UnsupportedSVGError before
    adding anything when the SVG cannot be reproduced faithfully.
    """
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    from matplotlib.transforms import Affine2D

    (left, top, vb_w, vb_h), shapes = parse_svg(svg, current_color)
    scale = min(width / vb_w, height / vb_h)
    place = (
        Affine2D()
        .translate(-left - vb_w / 2, -top - vb_h / 2)
        .scale(scale, -scale)
        .translate(cx, cy)
    )
    origin, unit = ax.transData.transform([(0, 0), (1, 0)])
    pt_per_data = abs(unit[0] - origin[0]) * 72.0 / ax.figure.dpi
    for shape in shapes:
        fill = None if shape.fill is None else (*shape.fill[:3], shape.fill[3] * alpha)
        stroke = (
            None
            if shape.stroke is None
            else (*shape.stroke[:3], shape.stroke[3] * alpha)
        )
        patch = ax.add_patch(
            PathPatch(
                Path(shape.vertices, shape.codes),
                transform=place + ax.transData,
                facecolor=fill if fill is not None else "none",
                edgecolor=stroke if stroke is not None else "none",
                linewidth=shape.stroke_width * scale * pt_per_data if stroke else 0.0,
                capstyle=shape.capstyle,
                joinstyle=shape.joinstyle,
                fill=fill is not None,
                zorder=6,
            )
        )
        if shape.clip is not None:
            patch.set_clip_path(Path(*shape.clip), place + ax.transData)
    return len(shapes)


__all__ = ["UnsupportedSVGError", "draw_svg_vector", "parse_svg"]

# EOF
