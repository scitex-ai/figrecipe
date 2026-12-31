---
description: |
  [TOPIC] Python API
  [DETAILS] Public callables grouped by area — figures, save/reproduce, layout, styles, diagrams, inspection.
tags: [figrecipe-python-api]
---

# Python API

```python
import figrecipe as fr
```

## Figures

| Symbol | Purpose |
|---|---|
| `subplots(...)` | Drop-in `matplotlib.pyplot.subplots` returning enriched wrappers |
| `Figz` | Multi-panel bundle (`.fig.zip`) |
| `Pltz` | Single-plot bundle (`.plt.zip`) |
| `sns` | Seaborn passthrough (with style harmonization) |

Subplot recipes retain `sharex` and `sharey` Boolean and `"all"`, `"row"`,
`"col"`, `"none"` modes for replay, including shared-axis tick-label suppression.
Legacy recipes without those fields retain the historical unshared behavior;
the original sharing cannot be inferred retroactively. Controls using real YAML
round trips and outside legends are in
`tests/figrecipe/_wrappers/test__subplots.py`. This covers construction-time
sharing, not arbitrary sharing changes made later through raw Matplotlib axes.

`ax.twinx()` and `ax.twiny()` create Matplotlib axes whose plots and labels
appear in image exports. Recipes and recipe-based data exports omit the twin.
Use `fr.save(fig, "dual-axis.png", save_recipe=False)` for the complete image,
or draw each series in a subplot and share the common axis for a reproducible
recipe.

## Save / load / reproduce

| Symbol | Purpose |
|---|---|
| `save(fig, path)` | Save image + recipe YAML + data CSVs |
| `load(path)` | Same as `reproduce(path)` |
| `reproduce(path)` | Re-render from a recipe, its image or a bundle |
| `save_bundle(...)` | ZIP bundle (spec.json + data.csv + exports) |
| `load_bundle(...)` | Inverse of `save_bundle` |
| `reproduce_bundle(...)` | Redraw from `spec.json`; loses mm sizes ([06_bundle.md](06_bundle.md)) |

## Layout / composition

| Symbol | Purpose |
|---|---|
| `compose(sources, layout=...)` | Multi-panel composition of saved files |
| `align_panels(...)` | Align edges of panels |
| `distribute_panels(...)` | Even spacing |
| `align_smart(...)` | Heuristic alignment |
| `crop(img, ...)` | Whitespace-aware image cropping |

## Styles

| Symbol | Purpose |
|---|---|
| `load_style(name)` | Apply a preset (e.g. `"SCITEX"`, `"MATPLOTLIB"`) |
| `unload_style()` | Reset rcParams to matplotlib's defaults, not to your own |
| `list_presets()` | Enumerate available preset names |
| `colors` | Curated palette accessors |
| `signature`, `caption_with_signature` | Provenance string + caption helper |

## Diagrams

| Symbol | Purpose |
|---|---|
| `Diagram` | Box-and-arrow diagrams; for Mermaid / Graphviz text see [07_diagram.md](07_diagram.md) |

## Inspection / validation / extraction

| Symbol | Purpose |
|---|---|
| `info(spec)` | Summarize a recipe |
| `validate(path)` | Check that two replays of a recipe agree |
| `extract_data(spec)` | Recover plotted arrays from a recipe |

## Interactive

| Symbol | Purpose |
|---|---|
| `gui()` | Launch interactive editor (requires `[editor]` extra) |

## See also

- [04_cli-reference.md](04_cli-reference.md) — CLI mirroring most of this surface
- [16_plot-types.md](16_plot-types.md) — full catalog of plot types
- [05_styles.md](05_styles.md) — preset details
- [07_diagram.md](07_diagram.md) — Diagram backends
