---
description: |
  [TOPIC] Quick start
  [DETAILS] Smallest example — subplots → plot → save (image, recipe and data).
tags: [figrecipe-quick-start]
---

# Quick Start

## Hello plot

```python
import figrecipe as fr

fig, ax = fr.subplots()
ax.plot([1, 2, 3], [1, 4, 9], label="quadratic")
ax.set_xyt("x", "y", "Demo")
fr.save(fig, "demo.png")        # writes demo.png, demo.yaml and demo_data/*.csv
```

## Reproduce from a recipe

```python
fig, ax = fr.reproduce("demo.yaml")   # or "demo.png"
```

## Compose multiple panels

```python
for name, y in (("a", [1, 4, 9]), ("b", [9, 4, 1])):
    fig, ax = fr.subplots(axes_width_mm=60, axes_height_mm=40)
    ax.plot([1, 2, 3], y)
    fr.save(fig, f"{name}.png")

# Sources are saved files. One row of equally high panels keeps their true size.
fig, axes = fr.compose(layout=[["A", "B"]], sources={"A": "a.yaml", "B": "b.yaml"})
fr.save(fig, "two-panel.png")
```

A grid of `(row, col)` keys draws every panel at one size, whatever its own:
see [17_composition.md](17_composition.md).

## Crop whitespace

```python
from figrecipe import crop
crop("demo.png", output_path="demo-tight.png")
```

## Apply a publication style

```python
fr.load_style("SCITEX")          # mm-precision, journal-friendly
fig, ax = fr.subplots()
# … plot …
fr.save(fig, "paper-fig.pdf")
```

## Next

- [03_python-api.md](03_python-api.md) — full surface
- [04_cli-reference.md](04_cli-reference.md) — `figrecipe` CLI
- [16_plot-types.md](16_plot-types.md) — all supported plot types
- [17_composition.md](17_composition.md) — multi-panel layouts
- [05_styles.md](05_styles.md) — SCITEX / MATPLOTLIB presets
