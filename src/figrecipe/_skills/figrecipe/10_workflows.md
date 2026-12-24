---
description: |
  [TOPIC] Workflows
  [DETAILS] quick recipes for plots, multi-panel figures, diagrams, cropping, and data extraction.
tags: [figrecipe-workflows, figrecipe]
---


# Common Workflows

### "I need a simple plot"

```python
fig, ax = fr.subplots(axes_width_mm=85, axes_height_mm=60)  # the axes, not the page
ax.plot(x, y, label="data")
ax.set_xlabel("Time (s)")
ax.set_ylabel("Amplitude")
fr.save(fig, "plot.png")
```

### "I need a multi-panel figure"

```python
# From code
fig, axes = fr.subplots(nrows=2, ncols=3, axes_width_mm=40, axes_height_mm=28)
for ax, data in zip(axes.flat, datasets):
    ax.plot(data)
fr.save(fig, "panels.png")

# From existing images
fig, axes = fr.compose(
    layout=[["A", "B"], ["C", "D"]],
    sources={"A": "a.png", "B": "b.png", "C": "c.png", "D": "d.png"},
    panel_labels=True,  # A, B, C, D; label_style="lowercase" for a, b, c, d
)
fr.save(fig, "composed.png")
```

### "I need a diagram (not a data plot)"

```python
d = fr.Diagram(title="Pipeline", gap_mm=10)
d.add_box("raw", "Raw data")
d.add_box("fit", "Fit")
d.add_arrow("raw", "fit")
d.save("flow.png")
```

For Mermaid or Graphviz text see [07_diagram.md](07_diagram.md).

### "I need to crop whitespace"

```python
fr.crop("figure.png", output_path="figure_cropped.png", margin_mm=2)  # no PDF
```

### "I need to extract data from a figure"

```python
data = fr.extract_data("plot.yaml")   # the recipe, not the image
# {call_id: {"x": array, "y": array}}
```

## Detailed Sub-skills

- [15_quick-start.md](15_quick-start.md) — Core workflow: subplots, save, reproduce
- [16_plot-types.md](16_plot-types.md) — All plot types with examples
- [17_composition.md](17_composition.md) — Multi-panel figure composition
- [18_cropping.md](18_cropping.md) — Figure cropping
- [05_styles.md](05_styles.md) — Style presets
- [07_diagram.md](07_diagram.md) — Diagrams (Mermaid, Graphviz)

### Table column names and plot roles

In the editor Data page, the column name stays unchanged. A separate localized
**X axis** or **Y axis** badge identifies its assigned plot role; matching colors
continue down the column. Clearing the assignment removes the badge. The shared
SDK still owns sorting, resizing, cell selection and editing.
