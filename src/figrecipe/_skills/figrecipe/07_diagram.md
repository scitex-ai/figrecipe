---
description: |
  [TOPIC] Diagram
  [DETAILS] Box-and-arrow diagram builder and Mermaid/Graphviz diagram compilation via fr.Diagram.
tags: [figrecipe-diagram, figrecipe]
---


# Diagrams

figrecipe supports two diagram types: box-and-arrow builders (Python API) and text-format diagrams (Mermaid and Graphviz).

## fr.Diagram — Box-and-arrow builder

```python
import figrecipe as fr

diagram = fr.Diagram(width_mm=110, height_mm=45)
diagram.add_box(
    "input", "Input", shape="box",
    x_mm=25, y_mm=22, width_mm=35, height_mm=18,
)
diagram.add_box(
    "output", "Output", shape="box",
    x_mm=85, y_mm=22, width_mm=35, height_mm=18,
)
diagram.add_arrow("input", "output")
path = diagram.save("flow.png", save_debug=False)
```

Box positions (`x_mm`, `y_mm`) are **centres in millimetres**, not top-left
corners. With the explicit canvas size above, `(0, 0)` is the bottom-left
and y increases upward. Leave at least half a box's width/height between
its centre and the canvas edge so the box fits.

`diagram.render()` returns a Matplotlib `(fig, ax)` pair; its optional first
argument is an axes, **not a filename**. Use `diagram.save(path)` (also
available as `render_to_file(path)`) to write an image. A valid save also
writes the diagram recipe beside it. `save_debug=False` omits the separate
debug image. If layout validation fails, the returned path has a `_FAILED`
suffix and an error reports the failed rule and offending element IDs;
that diagnostic is not a valid output, and no recipe is written for it.
A path without a suffix gets matplotlib's `savefig.format` (PNG by default),
and the returned path has it. `save_hitmap=True` writes `<stem>_hitmap.png`
with a JSON colour map beside any format, SVG and PDF too.
Failure reporting also applies to SVG output: it does not depend on Pillow
reading raster dimensions. `tests/integration/test_diagram_svg_failure_logging.py`
checks actual PNG/SVG diagnostics through both save names, with debug output
enabled and disabled, plus successful PNG exports and a file-write failure.

## Fast in-memory SVG for web pages

`diagram.to_svg(validate=False)` returns a `DiagramSVG` (`svg` text,
`width`, `height`, and `boxes`: box id -> `(x, y, w, h)` in SVG user units,
top-left origin). It crops from matplotlib's tight bounding box instead of
the pixel scan `save("x.svg")` uses, so it stays fast on large diagrams
(46 boxes: about 0.4 s end to end instead of about 4.3 s), writes no
files, and is byte-stable for the same diagram. `validate=False` also skips
the layout rules; use it for programmatic diagrams placed by `auto_layout`.
Use `boxes` to lay clickable regions over the image.

## Graph data to SVG: `render_graph` (figrecipe owns the graph engine)

```python
from figrecipe.diagram import render_graph

drawn = render_graph(
    [{"id": "a", "title": "data.csv", "subtitle": "Input", "shape": "file"},
     {"id": "r", "title": "fit.py", "subtitle": "Processing", "shape": "box", "state": "run"},
     {"id": "c", "title": "auc", "subtitle": "Claim", "shape": "stadium", "state": "supported"}],
    [{"source": "a", "target": "r"}, {"source": "r", "target": "c"}],
)          # -> DiagramSVG(svg, width, height, boxes)
```

`layout="auto"` uses Graphviz `dot` when the system binary is installed
(`apt install graphviz`), else figrecipe's layered layout; force either with
`layout="dot"` / `"layered"`. Colours come from `GRAPH_STATES`
(run, file, supported, not_supported, not_checkable, failing, ...).

Roles for provenance (claim) graphs: scitex-clew supplies the graph data and
calls `render_graph`; scitex-live-paper displays the result (image + one
button per box); the hub draws nothing. See the scitex-clew skill (evidence
provider) and the scitex-live-paper skill (graph-render port).

## Mermaid diagrams

```python
from figrecipe._diagram._mermaid.mermaid import Mermaid

m = Mermaid("graph LR; A-->B; B-->C")
m.render("flow.png")
```

## Graphviz diagrams

```python
from figrecipe._diagram._graphviz.graphviz import Graphviz

g = Graphviz("digraph { A -> B -> C }")
g.render("graph.png")
```

## CJK text and recipe geometry

Native diagram box text, container/diagram titles and arrow labels append the
installed CJK fallback without requiring an earlier `fr.subplots()` call.
Set `FIGRECIPE_CJK_FONT` to an installed family name before the first font
lookup when the built-in candidate list does not select the font you need.
The original serif, sans-serif and plain-code monospace choices are retained;
font files must also be available in the environment that replays the recipe.
Syntax-highlighted code text has its own rendering path.

Arrow endpoint adjustments, label offsets and margins are saved with the
recipe, so a positioned label does not move back over its arrow on replay.
Older recipes retain their previous defaults; reconstruct any adjustments
omitted by an older writer before resaving them.

## Diagram presets

```python
from figrecipe._diagram import list_presets, get_preset

presets = list_presets()
# {name: description}: workflow, decision, pipeline, hierarchy, comparison, scientific

preset = get_preset("workflow")
```

## MCP tools

| Tool | Purpose |
|------|---------|
| `diagram_create` | Create diagram from spec dict |
| `diagram_render` | Render diagram to image |
| `diagram_compile_mermaid` | Turn a spec into Mermaid text |
| `diagram_compile_graphviz` | Turn a spec into Graphviz DOT text |
| `diagram_list_presets` | List available diagram presets |
| `diagram_get_preset` | Get preset configuration |
| `diagram_get_backends` | List available render backends |
| `diagram_get_paper_modes` | List paper size modes |
| `diagram_split` | Split diagram across pages |

## CLI: figrecipe diagram

```bash
# Render a Mermaid file
figrecipe diagram render flow.mmd flow.png

# Write a new diagram file
figrecipe diagram create flow.mmd --type workflow

# List available backends
figrecipe diagram show-backends
```

## Diagram schema types

```python
from figrecipe._diagram import (
    DiagramSpec,    # full diagram specification
    NodeSpec,       # node definition
    EdgeSpec,       # edge/arrow definition
    DiagramType,    # workflow, decision, pipeline, hierarchy, comparison
    PaperMode,      # draft, publication
    SpacingLevel,   # tight, compact, medium, large
    ColumnLayout,   # column arrangement hints
    LayoutHints,    # layout algorithm hints
    PaperConstraints,
)
```

## Icons, container padding and text size

- Icons (built-in, local SVG/PNG, or versioned packs such as Font Awesome
  Free) are drawn as vector paths: see [33_diagram-icons](33_diagram-icons.md).
- A container always keeps `container_padding_mm` between its edges and its
  children on every side (plus an 8 mm title reserve on top). An explicit
  container geometry that is too tight is grown, never shrunk.
- Diagram text uses the active style's sizes (SCITEX: title 8 pt, box labels
  7 pt, detail and arrow labels 6 pt) and is never smaller than 6 pt. One
  diagram mm is one printed mm, so these are final sizes unless you rescale
  the saved file.
- Strokes come from the style too: box and container outlines use the axes
  frame thickness (SCITEX 0.2 mm), arrows the data line width (SCITEX
  0.32 mm). `add_arrow(..., linewidth_mm=...)` still overrides one arrow.
