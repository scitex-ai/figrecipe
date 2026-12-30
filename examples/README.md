# FigRecipe Examples

Demonstration scripts showcasing FigRecipe's capabilities for reproducible scientific figures.

## Quick Start

With FigRecipe installed, run the bundle example from the repository root.
It writes a ZIP archive and replay files to `01_bundle_format_out/` in
your current directory.

```bash
python examples/01_bundle_format.py
```

```bash
# From the repository root, in the Python environment with the requirements below
./examples/00_run_all.sh
```

The runner skips interactive and special-purpose examples. Run the CLI demo
with `./examples/11_cli_commands.sh`.

The graph example exports Mermaid, Graphviz, and YAML source files. It also
renders a PNG when Mermaid CLI or Graphviz is installed. The diagram-icon example downloads its pinned icon pack if it
is absent from the cache.

## Examples

| # | File | Description |
|---|------|-------------|
| 01 | `01_bundle_format.py` | ZIP bundle: save, load, reproduce |
| 02 | `02_plot_and_reproduce_all.py` | Built-in plot types with reproduction validation |
| 03 | `03_composition.py` | Tiled composition and an 85 mm two-panel PDF |
| 04 | `04_statistical_annotations.py` | Synthetic bracket styles and captions saved in the recipe |
| 05 | `05_style_anatomy.py` | Annotated SCITEX style parameter reference |
| 06 | `06_style_switching.py` | Style switching (SCITEX vs matplotlib) |
| 07 | `07_csv_workflow.py` | CSV-first data workflow |
| 08 | `08_diagram.py` | Scientific diagrams (Mermaid, Graphviz, YAML) |
| 09 | `09_diagram.py` | Box-and-arrow diagrams (mm-based, see below) |
| 10 | `10_mcp.py` | MCP integration for AI agents |
| 11 | `11_cli_commands.sh` | CLI: info, reproduce, validate, crop, extract |
| 12 | `12_six_stat_annotation.py` | Rendering computed results with `StatResult` |
| 99 | `99_gui_editor.py` | Interactive Django+React visual editor |

## CSV workflow

Run `python examples/07_csv_workflow.py` from the repository root. It writes
synthetic sample data, an editable JSON plot spec, and two figures to
`07_csv_workflow_out/`.

After you edit the CSV, regenerate the plot from its spec. Use the saved YAML
recipe to replay the original figure with the data captured at save time.

```bash
figrecipe plot 07_csv_workflow_out/csv_workflow_spec.json -o 07_csv_workflow_out/updated.png
figrecipe reproduce 07_csv_workflow_out/csv_workflow_demo.yaml -o 07_csv_workflow_out/replayed.png
```

## Diagram layouts

The documentation gallery shows smaller versions of the left-to-right and
top-to-bottom layouts in `09_diagram.py`.

Left-to-right pipeline:

<p align="center">
  <img src="../docs/sphinx/_static/quickstart_diagram_lr.png" alt="Left-to-right pipeline" width="100%"/>
</p>

Top-to-bottom architecture:

<p align="center">
  <img src="../docs/sphinx/_static/quickstart_diagram_tb.png" alt="Top-to-bottom architecture" width="40%"/>
</p>

## Output Directories

Each example creates an `*_out/` directory:
```
examples/
  01_bundle_format_out/
  02_plot_and_reproduce_all_out/
  03_composition_out/
  04_statistical_annotations_out/
  ...
```

## Requirements

- Python 3.10+
- FigRecipe and SciTeX installed from the repository root with `pip install -e . scitex`. The full runner uses `scitex` for session setup in other examples.
