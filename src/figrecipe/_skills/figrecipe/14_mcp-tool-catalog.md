---
description: |
  [TOPIC] Mcp Tool Catalog
  [DETAILS] Per-type plot tools, SciTeX scientific plot tools, diagram tools, and MCP resource URIs.
tags: [figrecipe-mcp-tool-catalog, figrecipe]
---


# MCP Tool Catalog

Companion to [12_mcp-tools.md](12_mcp-tools.md).

## Per-type plot tools

Individual tools for each standard matplotlib plot type. Accept `data_file` + column names or inline arrays. `width_mm` and `height_mm` are the size of the axes.

| Tool | Plot type |
|------|-----------|
| `plt_line` | Line plot |
| `plt_step` | Step plot |
| `plt_loglog`, `plt_semilogx`, `plt_semilogy` | Line plot with log axes |
| `plt_scatter` | Scatter plot |
| `plt_bar` | Vertical bar chart |
| `plt_barh` | Horizontal bar chart |
| `plt_hist` | Histogram |
| `plt_hist2d` | 2D histogram |
| `plt_boxplot` | Box plot |
| `plt_violinplot` | Violin plot |
| `plt_errorbar` | Error bar plot |
| `plt_fill` | Filled polygon |
| `plt_fill_between` | Filled band |
| `plt_fill_betweenx` | Horizontal filled band |
| `plt_stackplot` | Stacked area |
| `plt_contour` | Contour lines |
| `plt_contourf` | Filled contours |
| `plt_imshow` | Image / heatmap |
| `plt_matshow`, `plt_spy` | Matrix, its non-zero entries |
| `plt_pcolormesh`, `plt_pcolor` | 2D grid mesh |
| `plt_pie` | Pie chart |
| `plt_stem` | Stem plot |
| `plt_eventplot` | Event sequences |
| `plt_stairs` | Stair/step plot |
| `plt_hexbin` | Hexbin density |
| `plt_quiver` | Vector field |
| `plt_streamplot` | Flow streamlines |
| `plt_ecdf` | Empirical CDF |
| `plt_acorr` | Autocorrelation |
| `plt_xcorr` | Cross-correlation |
| `plt_psd` | Power spectral density |
| `plt_csd` | Cross spectral density |
| `plt_specgram` | Spectrogram |
| `plt_cohere` | Coherence |
| `plt_magnitude_spectrum`, `plt_phase_spectrum`, `plt_angle_spectrum` | Spectra |

## SciTeX scientific plot tools

| Tool | Plot type |
|------|-----------|
| `fr_line` | Styled line |
| `fr_shaded_line` | Line with error band |
| `fr_mean_std` | Mean +/- std |
| `fr_mean_ci` | Mean with CI |
| `fr_median_iqr` | Median with IQR |
| `fr_violin` | Violin with points |
| `fr_scatter_hist` | Scatter + marginal histograms |
| `fr_heatmap` | Annotated heatmap |
| `fr_conf_mat` | Confusion matrix |
| `fr_raster` | Spike raster |
| `fr_ecdf` | ECDF (styled) |
| `fr_fillv` | Vertical fill regions |
| `fr_image` | Image with scale bar |
| `fr_rectangle` | Annotated rectangle |

## Diagram tools

| Tool | Purpose |
|------|---------|
| `diagram_create` | Create from spec dict |
| `diagram_render` | Render to image |
| `diagram_compile_mermaid` | Turn a spec into Mermaid text |
| `diagram_compile_graphviz` | Turn a spec into Graphviz DOT text |
| `diagram_list_presets` | List presets |
| `diagram_get_preset` | Get preset config |
| `diagram_get_backends` | List backends |
| `diagram_get_paper_modes` | List paper modes |
| `diagram_split` | Split across pages |

## MCP Resources

| Resource URI | Contents |
|-------------|---------|
| `figrecipe://spec-schema` | Full declarative spec format documentation |
| `figrecipe://cheatsheet` | Quick reference |
| `figrecipe://mcp-spec` | MCP tool specification format |
| `figrecipe://api/core` | Core API documentation |
| `figrecipe://integration` | Use with SciTeX |
