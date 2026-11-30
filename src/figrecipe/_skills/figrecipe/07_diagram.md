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
# ["WORKFLOW", "DECISION", "PIPELINE", "SCIENTIFIC"]

preset = get_preset("WORKFLOW")
```

## MCP tools

| Tool | Purpose |
|------|---------|
| `plt_diagram_create` | Create diagram from spec dict |
| `plt_diagram_render` | Render diagram to image |
| `plt_diagram_compile_mermaid` | Compile Mermaid text to image |
| `plt_diagram_compile_graphviz` | Compile Graphviz DOT to image |
| `plt_diagram_list_presets` | List available diagram presets |
| `plt_diagram_get_preset` | Get preset configuration |
| `plt_diagram_get_backends` | List available render backends |
| `plt_diagram_get_paper_modes` | List paper size modes |
| `plt_diagram_split` | Split diagram across pages |

## CLI: figrecipe diagram

```bash
# Render a Mermaid file
figrecipe diagram render flow.mmd -o flow.png

# Create from preset
figrecipe diagram create --preset WORKFLOW

# List available backends
figrecipe diagram --help
```

## Diagram schema types

```python
from figrecipe._diagram import (
    DiagramSpec,    # full diagram specification
    NodeSpec,       # node definition
    EdgeSpec,       # edge/arrow definition
    DiagramType,    # "flowchart", "sequence", etc.
    PaperMode,      # "A4", "letter", custom
    SpacingLevel,   # "compact", "normal", "spacious"
    ColumnLayout,   # column arrangement hints
    LayoutHints,    # layout algorithm hints
    PaperConstraints,
)
```

## Versioned icon packs

Register an unpacked pack once per Python process. For example, use the
`svgs` directory from a pinned Font Awesome Free release:

```python
from figrecipe.diagram import Diagram, register_icon_pack

register_icon_pack("fontawesome@6.7.2", "/path/to/Font-Awesome-6.7.2/svgs")
diagram = Diagram(width_mm=80, height_mm=40)
diagram.add_icon("mail", "fontawesome@6.7.2:solid/envelope", 40, 20, color="#096b69")
diagram.save("mail.svg", save_debug=False)
```

A directory provider resolves names to SVG files. A callable provider receives
the name and returns a local SVG, PNG, or JPEG path, which lets you adapt other
packs or your own cache. Register the same pack version before recipe replay.
Recipes record the named reference and asset SHA-256 after rendering. Replay
rejects a changed asset. Plain path-based SVG icons such as Font Awesome Free
remain vector artwork in SVG and PDF exports. More complex SVGs use the existing
SVG renderer and its optional dependencies. Retain each pack's license notices.

During an active Clew session, FigRecipe records the resolved asset as an input
and a successful standalone diagram and its saved recipe as outputs. This uses
the existing optional Clew bridge. Rendering works offline with local packs.
