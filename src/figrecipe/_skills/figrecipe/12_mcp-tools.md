---
description: |
  [TOPIC] Mcp Tools
  [DETAILS] figrecipe MCP tools for AI agents — creating, composing, cropping, validating, and extracting data from figures.
tags: [figrecipe-mcp-tools, figrecipe]
---


# MCP Tools

The main tools are prefixed `plt_`. For `fr_` and `diagram_` see
[14_mcp-tool-catalog.md](14_mcp-tool-catalog.md).

Start server: `figrecipe mcp start`

## Core figure tools

### plt_plot

Create a matplotlib figure from a declarative specification dict.

```python
result = plt_plot(
    spec={
        "figure": {"width_mm": 80, "height_mm": 60, "style": "SCITEX"},
        "plots": [
            {"type": "line", "x": [1,2,3,4,5], "y": [1,4,9,16,25],
             "color": "blue", "label": "quadratic"}
        ],
        "xlabel": "X",
        "ylabel": "Y",
        "title": "My Plot",
    },
    output_path="figure.png",
    dpi=300,
    save_recipe=True,
)
# result: {"image_path": "figure.png", "recipe_path": "figure.yaml",
#          "success": True, "warnings": [], "sources": "..."}
```

`width_mm` and `height_mm` are the size of the axes, here and in the per-type
tools; labels and margins come on top. The MATPLOTLIB style ignores them.

### Where the numbers come from

Do not write a source line yourself, and do not put one into `caption`: the tool
writes it from the origin recorded beside the project file.

- Numbers in a CSV file of the project: pass `data_file`. Nothing else to do.
- Inline numbers taken from project files: name them in `source_files`.
- Read `sources` in the result and tell the user what it says. If no origin is
  recorded, say so; never invent one. Numbers the user typed have no source file.

### Warnings

`warnings` is in the result of `plt_plot` and of every per-type plot tool. It
lists what is wrong with the finished figure, as
`{"code": ..., "message": ...}`, and is empty when all is well. Pass each
message on to the user or act on it. The codes are stable, so programs may
branch on them; the messages are prose and may be reworded.

| Code | Meaning | What to do |
|---|---|---|
| `marks_outside_axes` | Marks are drawn beyond the axes, over tick labels or other panels | Widen `xlim` or `ylim`, or leave `clip_on` out |
| `tick_labels_overlap` | Neighbouring tick labels are drawn over each other | Make the figure larger, or show fewer or shorter labels |
| `bar_axis_not_zero` | The axis of a bar chart leaves out the bars' base, so bar lengths overstate differences | Say so next to the chart, drop the limit, or draw a line |
| `missing_glyphs` | No installed font has a character, so an empty box is drawn | Install a font that has it, or reword the text |

Full spec format: see `figrecipe://spec-schema` MCP resource.

`x` may be numbers, dates or labels, in `plt_plot` and in every tool that draws
against x (`plt_line`, `plt_scatter`, `plt_bar`, ...). Pass a monthly series as
`x=["2025-10", "2025-11", "2025-12"]`, never as 1, 2, 3: the axis shows the text
as written, thinned to what fits.

### plt_reproduce

Reproduce a figure from a saved YAML recipe.

```python
result = plt_reproduce(
    recipe_path="figure.yaml",
    output_path=None,        # defaults to figure.reproduced.png
    format="png",            # "png", "pdf", "svg"
    dpi=300,
)
# result: {"output_path": "figure.reproduced.png", "success": True}
```

### plt_compose

Compose multiple figures into one panel figure.

```python
# A list: images keep their size, recipes get 60 x 45 mm (0.59.0: their own)
result = plt_compose(
    sources=["panel_a.png", "panel_b.png", "panel_c.png"],
    output_path="figure.png",
    layout="horizontal",       # "horizontal", "vertical", "grid"
    gap_mm=5.0,
    panel_labels=True,
    label_style="uppercase",   # "uppercase", "lowercase", "numeric"
    dpi=300,
    save_recipe=True,
)

# Free-form mm-based (dict sources)
result = plt_compose(
    sources={
        "panel_a.yaml": {"xy_mm": [0, 0], "size_mm": [80, 50]},
        "panel_b.yaml": {"xy_mm": [90, 0], "size_mm": [80, 50]},
    },
    output_path="figure.png",
    canvas_size_mm=[180, 60],
)
# result: {"output_path": ..., "success": True, "layout_spec": ..., "recipe_path": ...}
```

## Image processing

### plt_crop

Crop whitespace from a figure image.

```python
result = plt_crop(
    input_path="figure.png",
    output_path=None,          # defaults to figure_cropped.png
    margin_mm=1.0,
    overwrite=False,
)
# result: {"output_path": "figure_cropped.png", "success": True}
```

## Information and validation

### plt_info

Get metadata about a recipe file.

```python
result = plt_info(
    recipe_path="figure.yaml",
    verbose=False,
)
# result: dict with figure dimensions, axes count, call counts, etc.
```

### plt_validate

Check that two replays of a recipe agree. It does not compare with the original
image.

```python
result = plt_validate(
    recipe_path="figure.yaml",
    mse_threshold=100.0,
)
# result: {"valid": True, "mse": 0.5, "message": "...", "recipe_path": "..."}
```

### plt_extract_data

Extract plotted data arrays from a recipe.

```python
result = plt_extract_data(recipe_path="figure.yaml")
# result: {"call_id": {"x": [...], "y": [...]}, ...}
# Arrays are serialized as lists for JSON compatibility
```

## Discovery

### plt_get_plot_types

```python
result = plt_get_plot_types()
# result: {
#   "plot_types": ["line", "scatter", "bar", ...],
#   "mapping": {"line": "plot", "scatter": "scatter", ...},
#   "categories": {
#     "line_curve": ["line", "plot", "step", ...],
#     "scatter_points": ["scatter"],
#     ...
#   }
# }
```

### plt_list_styles

```python
result = plt_list_styles()
# result: {"presets": ["MATPLOTLIB", "SCITEX"], "count": 2}
```

## More tools

- Per-type plot tools, SciTeX scientific plot tools, Diagram tools, and MCP Resources — see [14_mcp-tool-catalog.md](14_mcp-tool-catalog.md)
