---
name: figrecipe
description: |
  [WHAT] Publication-ready matplotlib figures with mm-precision layouts, YAML recipes, declarative specs, multi-panel composition, whitespace cropping, style presets (SCITEX, MATPLOTLIB), and box-and-arrow diagrams.
  [WHEN] Use when the user asks to "make a figure", "plot this data", "save a figure", "lay out panels at exact mm sizes", "compose panels A/B/C", "crop whitespace", "reproduce a figure", "plot mean ± CI", "confusion matrix", "raster plot", "apply SCITEX style".
  [HOW] `import figrecipe` for the Python API; see leaf skills for entry points.
tags: [figrecipe]
allowed-tools: mcp__scitex__plt_*
primary_interface: mixed
interfaces:
  python: 3
  cli: 1
  mcp: 3
  skills: 2
  hook: 0
  http: 0
---


# figrecipe

> **Interfaces:** Python ⭐⭐⭐ · CLI ⭐ · MCP ⭐⭐⭐ · Skills ⭐⭐ · Hook — · HTTP —

## Installation & import

`pip install figrecipe` installs the standalone:

```python
import figrecipe
```

This package does not ship as a submodule of the `scitex` umbrella.

## Put information beside its target

Keep labels, values, units, and brief explanations on or adjacent to the marks,
slices, nodes, or arrows they describe. Prefer direct labeling when it fits
legibly; color reinforces identity rather than requiring a distant legend lookup.
For small pie slices, use short adjacent labels with clear leaders. A separate
legend or table is appropriate when direct labels would collide, obscure data,
or make a dense shared encoding harder to read. Inspect the exported figure at
its final display size before choosing the exception.

## Sub-skills

### Mandatory
* [01_installation](01_installation.md) — pip install + extras + verify
* [02_quick-start](02_quick-start.md) — subplots → save → reproduce
* [03_python-api](03_python-api.md) — Public callables grouped by area
* [04_cli-reference](04_cli-reference.md) — `figrecipe` console entry

### Deep-dive
* [05_styles](05_styles.md) — Style presets, SCITEX/MATPLOTLIB, custom styles
* [06_bundle](06_bundle.md) — ZIP bundle format (spec.json + data.csv + exports)
* [07_diagram](07_diagram.md) — Box-and-arrow diagrams, Mermaid, Graphviz
* [33_diagram-icons](33_diagram-icons.md) — Vector SVG icons, Font Awesome Free (pinned, cached, CC BY credit)
* [15_quick-start](15_quick-start.md) — Legacy quick-start (preserved)
* [16_plot-types](16_plot-types.md) — All supported plot types with examples
* [17_composition](17_composition.md) — Multi-panel figure composition (tiled, grid, mm-based) and what it does to panel sizes
* [18_cropping](18_cropping.md) — Figure cropping, whitespace removal
* [24_l-shaped-scale-bar](24_l-shaped-scale-bar.md) — L-shaped time/amplitude scale bar for axis-off trace / EEG panels
* [26_tight-layout-and-page-filling](26_tight-layout-and-page-filling.md) — use the page tightly (tiled over grid, never stretch); fr.empty_cells / fr.layout_report as the deterministic foundation

### Workflows
* [31_editor-data-and-fit](31_editor-data-and-fit.md) — direct worksheet entry, provenance locks, Fit, export, and current table-close semantics
* [10_workflows](10_workflows.md) — Common figure workflows
* [32_clew-provenance](32_clew-provenance.md) — what scitex-clew records for a saved figure; `derived_from` declared only for an unchanged `fr.reproduce`d figure (level-2 minimal slice)
* [11_cli-reference](11_cli-reference.md) + [13_cli-extras](13_cli-extras.md) — Extended CLI notes
* [12_mcp-tools](12_mcp-tools.md) + [14_mcp-tool-catalog](14_mcp-tool-catalog.md) — MCP tool reference

### Standards
* [20_return-fig](20_return-fig.md) — Convention: plotting functions must return fig
* [21_figure-prep-playbook](21_figure-prep-playbook.md) — Eight-rule playbook for publication-bound figures (real data, NaN handling, common scale, representative-example criteria, config-as-SSoT, figrecipe dogfood, L-shaped scale bar on signal traces, six-stat annotation doctrine + heatmap colorbar)
* [22_nan-sentinel-on-read](22_nan-sentinel-on-read.md) — Convert storage-layer sentinels (e.g. `-32768`) to `np.nan` at the figure layer; example: neurovista ECoG gap sentinel
* [23_no-synthetic-data-policy](23_no-synthetic-data-policy.md) — figrecipe rendering-side guard for the ecosystem no-synthetic-data policy (canonical home in scitex-dev scientific)
* [24_l-shaped-scale-bar](24_l-shaped-scale-bar.md) — L-shaped scale-bar convention for representative signal-trace panels (hide axes; lower-left time + amplitude bars sharing a corner); worked-example leaf for playbook rule 7
* [25_figure-prep-checklist](25_figure-prep-checklist.md) — pre-render merge-gate checklist + anti-patterns companion to the playbook (21)
* [27_six-stat-annotation-doctrine](27_six-stat-annotation-doctrine.md) — every stat annotation carries n/CI/method/p/effect/statistic (italic symbols, N-vs-n), and every 2D heatmap ships a labelled colorbar; worked-example leaf for playbook rule 8, checked by STX-FM017/STX-FM018
* [28_never-silently-discard](28_never-silently-discard.md) — never drop a property the author explicitly set without warning; suppress reversibly (locations, never a formatter) and assert on the RENDERED output, because an object-level assertion is blind to this corruption (it shipped a blank-axis comodulogram to review)

## At a glance

- MCP tools — see [12_mcp-tools.md](12_mcp-tools.md)
- CLI commands — see [11_cli-reference.md](11_cli-reference.md)
- Env vars — see [30_env-vars.md](30_env-vars.md)
