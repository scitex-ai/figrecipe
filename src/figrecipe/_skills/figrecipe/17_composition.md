---
description: |
  [TOPIC] Composition
  [DETAILS] combining multiple recipe files or images into a single figure in tiled, grid or mm-based layout.
tags: [figrecipe-composition, figrecipe]
---


# Composition

## fr.compose()

```python
def compose(
    sources: dict,
    layout=None,                       # (nrows, ncols), or rows of labels
    canvas_size_mm: Optional[Tuple[float, float]] = None,
    width_mm: Optional[float] = None,  # tiled mode only
    gap_mm: float = 2.0,               # tiled mode only
    dpi: int = 300,
    panel_labels: bool = False,
    label_style: str = "uppercase",    # "uppercase", "lowercase", "numeric"
    caption: Optional[str] = None,
    panel_captions: Optional[List[str]] = None,
    max_whitespace_frac: Optional[float] = None,
    **kwargs,
) -> Tuple[RecordingFigure, RecordingAxes | ndarray | list]
```

Three modes are auto-detected from `sources` and `layout`. They differ in what
happens to the size of a panel:

| Mode | Size of the panels |
|---|---|
| Tiled | true size if the rows are equally wide and each row equally high; else scaled |
| Grid | **one size for all axes**; the size they were made at is lost |
| mm | what `size_mm` says |

## Mode 1: Tiled

```python
fig, axes = fr.compose(
    layout=[["A", "B"], ["C"]],
    sources={"A": "panel_a.yaml", "B": "panel_b.yaml", "C": "panel_c.yaml"},
    panel_labels=True,
)
```

Every panel keeps its aspect ratio. Without `width_mm` the widest row sets the
width and the other rows are scaled up to it (text keeps its size in pt).

## Mode 2: Grid-based

Sources keyed by `(row, col)` tuples. The panels are redrawn into equal axes. Set
their size with `axes_width_mm=`, `axes_height_mm=`, `space_w_mm=` and
`space_h_mm=`; `gap_mm` and `canvas_size_mm` have no effect here.

```python
import figrecipe as fr

fig, axes = fr.compose(
    layout=(1, 2),
    sources={
        (0, 0): "panel_a.yaml",
        (0, 1): "panel_b.yaml",
    },
    axes_width_mm=60, axes_height_mm=40,
    panel_labels=True,
)
fr.save(fig, "composed_2panel.png")
```

Layout is auto-detected if not provided (uses max row/col from keys).

## Mode 3: Mm-based free-form

Sources keyed by file path, with explicit `xy_mm` and `size_mm`.

```python
fig, axes = fr.compose(
    canvas_size_mm=(180, 120),
    sources={
        "panel_a.yaml": {"xy_mm": (8, 8), "size_mm": (80, 48)},
        "panel_b.yaml": {"xy_mm": (92, 8), "size_mm": (80, 48)},
        "panel_c.yaml": {"xy_mm": (8, 64), "size_mm": (164, 48)},
    },
    panel_labels=True,
)
fr.save(fig, "composed_freeform.png")
```

`xy_mm` is `(left, top)` offset from canvas origin (top-left = (0, 0)).

`size_mm` is the whole panel, labels included, and the panel is redrawn to fill
it. For true size give the numbers in the panel's recipe, `figure.content_size_mm`.
An explicit `canvas_size_mm` keeps the page size and panel positions when
saved. A visible figure caption adds a band below the page at the same width.
Use `fig.set_caption(...)` to store caption metadata without adding a band.
Leave room around the outer panels for their decorations. FigRecipe
warns when content extends beyond the page. If you omit `canvas_size_mm`,
FigRecipe infers the canvas from the source extents plus 5 mm of padding.

## MCP tool: plt_compose

```python
# A list: images keep their size, recipes get 60 x 45 mm (0.59.0: their own)
result = plt_compose(
    sources=["panel_a.png", "panel_b.png", "panel_c.png"],
    output_path="figure.png",
    layout="horizontal",     # "horizontal", "vertical", "grid"
    gap_mm=5.0,
    panel_labels=True,
    label_style="uppercase",
    dpi=300,
    save_recipe=True,
)
# result: {"output_path": ..., "success": True, "layout_spec": ..., "recipe_path": ...}

# Free-form mm-based via MCP
result = plt_compose(
    sources={
        "panel_a.yaml": {"xy_mm": [0, 0], "size_mm": [80, 50]},
        "panel_b.yaml": {"xy_mm": [90, 0], "size_mm": [80, 50]},
    },
    output_path="figure.png",
    canvas_size_mm=[180, 60],
)
```

`figrecipe compose a.yaml b.yaml -o out.png` places every panel at the size it was
saved with. A recipe that holds no size is placed at 60 x 45 mm.

## Alignment helpers

```python
import figrecipe as fr

# The figure, then the panels by (row, col).
# mode: left, right, top, bottom, center_h, center_v
fr.align_panels(fig, [(0, 0), (1, 0)], mode="left")

# Equal spacing; direction: horizontal, vertical
fr.distribute_panels(fig, [(0, 0), (0, 1), (0, 2)], direction="horizontal")

# Rows and columns at once
fr.align_smart(fig)
```

## Visibility helpers

```python
from figrecipe._composition import hide_panel, show_panel, toggle_panel

hide_panel(fig, (0, 1))     # invisible, but keeps its space
show_panel(fig, (0, 1))
toggle_panel(fig, (0, 1))
```

## Supported source formats

Composition accepts: `.yaml`, `.yml` (recipe files), `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`, `.gif`, `.webp`, `.svg` (SVG requires `cairosvg`).

## Panel labels and colorbars

`panel_labels=True` measures each rendered panel: the label sits left of its
tick labels / y label, level with the top of the row's titles, at one height
per row (or above the row when the gap is narrower than the letter). A
colorbar drawn in a source panel (`fig.colorbar(im, ax=ax, label=...)`) is
carried into the composed figure. Both survive save and `fr.reproduce`.

The letters follow the page. A tiled layout prints its own names when they are
single letters (`[["B", "A"]]` prints B, then A); otherwise the panels are
counted in reading order, whatever the order of `sources`. An empty grid cell
gets no letter. Panel captions and the data files of a grid bear the letter
of their panel. Two exceptions: if a panel has several axes, the captions count
the axes of the whole figure; and captions say (A), (B) in every `label_style`.

## Cropping on save

Grid, tiled, and inferred free-form compositions are cropped to the content
with a 1 mm margin when saved. An explicit free-form canvas keeps its full
page size.
