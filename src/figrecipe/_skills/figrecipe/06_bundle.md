---
description: |
  [TOPIC] Bundle
  [DETAILS] self-contained figures with spec.json, style.json, data.csv, and exported images.
tags: [figrecipe-bundle, figrecipe]
---


# Bundle Format

A bundle is a self-contained ZIP file containing everything needed to view, edit, and reproduce a figure.

## Bundle structure

```
my_figure.zip
└── my_figure/
    ├── spec.json          # WHAT to plot (semantic specification)
    ├── style.json         # HOW it looks (colors, fonts, sizes)
    ├── data.csv           # Raw data (immutable source)
    ├── recipe.yaml        # Reproducible recipe (for fr.reproduce())
    ├── recipe_data/       # Arrays of the recipe
    └── exports/
        ├── figure.png
        └── figure_hitmap.png   # with save_hitmap=True
```

## fr.save_bundle()

```python
def save_bundle(
    fig,
    path: str | Path,              # output .zip path (extension added if missing)
    dpi: Optional[int] = None,     # default from style or 300
    image_formats: Optional[list] = None,  # default: ["png"]
    save_hitmap: bool = False,
    verbose: bool = True,
) -> Path
```

```python
import figrecipe as fr
import numpy as np

fig, ax = fr.subplots(axes_width_mm=80, axes_height_mm=60)
ax.plot(np.linspace(0, 10, 100), np.sin(np.linspace(0, 10, 100)), id="sine")

bundle_path = fr.save_bundle(fig, "my_figure")
# → my_figure.zip
```

## fr.load_bundle()

```python
spec, style, data = fr.load_bundle("my_figure.zip")
# spec: dict (spec.json contents)
# style: dict (style.json contents)
# data: DataFrame or None (data.csv contents)
```

## Reproduce a bundle

```python
fig, ax = fr.reproduce("my_figure.zip")   # from the recipe: same sizes, all axes
```

`fr.reproduce_bundle("my_figure.zip")` redraws from `spec.json` and `style.json`
instead, so it shows edits to these files. It does not keep the axes size in mm
and draws the traces of all axes into one: do not use it for the final figure.

## Figz and Pltz classes

`Pltz` opens a single-plot bundle, `Figz` a multi-panel one:

```python
from figrecipe import Figz, Pltz

fr.save(fig, "plot.plt.zip")
plot = Pltz("plot.plt.zip")
plot.spec, plot.style, plot.data
```

## Principles

| Component | Editable | Notes |
|-----------|----------|-------|
| `spec.json` | Yes | Change to modify what is plotted |
| `style.json` | Yes | Change to modify appearance |
| `data.csv` | No | Immutable source data |
| `exports/` | No | Regenerated from spec + data |
| `cache/` | No | Regenerable, safe to delete |
