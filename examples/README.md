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

The runner skips interactive and special-purpose examples. Each run keeps
its outputs and `run.log` in a fresh `00_run_all_out/run.*/` folder in your
current directory. Use `./examples/00_run_all.sh --help` to see the usage
without starting a run. Run the CLI demo with `./examples/11_cli_commands.sh`.
It writes the figures, recipe, and extracted CSV to a fresh
`11_cli_commands_out/run.*/` folder in your current directory.

Run `09b_diagram_NG_patterns.py` and `10a_figrecipe_concept_diagram_error.py`
individually to see intentionally invalid diagrams. The batch runner skips
these validation demos.

## Examples

| # | File | Description |
|---|------|-------------|
| 01 | `01_bundle_format.py` | ZIP bundle: save, load, reproduce |
| 02 | `02_plot_and_reproduce_all.py` | Built-in plot types with reproduction validation |
| 03 | `03_composition.py` | Tiled composition and an 85 mm two-panel PDF |
| 04 | `04_statistical_annotations.py` | Synthetic bracket styles and captions saved in the recipe |
| 05 | `05_style_anatomy.py` | Labeled SCITEX trace and sample markers |
| 06 | `06_style_switching.py` | The same data in SCITEX and Matplotlib styles |
| 07 | `07_csv_workflow.py` | CSV-first data workflow |
| 08 | `08_diagram.py` | Scientific diagrams (Mermaid, Graphviz, YAML) |
| 09 | `09_diagram.py` | Box-and-arrow diagrams (mm-based, see below) |
| 10 | `10_mcp.py` | MCP integration for AI agents |
| 11 | `11_cli_commands.sh` | CLI: info, reproduce, validate, crop, extract |
| 11 | `11_complete_figure.py` | Two plots and a pipeline in a two-column PDF |
| 12 | `12_six_stat_annotation.py` | Rendering computed results with `StatResult` |
| 13 | `13_diagram_icons.py` | Vector diagram icons with caption credit |
| 99 | `99_gui_editor.py` | Interactive Django+React visual editor |

## Plot overview

With `figrecipe[scitex]` installed, run this from the repository root to
generate and replay just the line-plot example:

```bash
FIGRECIPE_DEV_REPRESENTATIVE_PLOTS=plot python examples/02_plot_and_reproduce_all.py
```

The script writes the original plot, its YAML recipe, and the reproduced
image under `02_plot_and_reproduce_all_out/` in your current directory.
Omit the environment variable to run the representative set. Use
`--no-pixel-perfect` to generate replays without comparing their pixels.

## Style examples

Run these from the repository root with FigRecipe installed.

```bash
python examples/05_style_anatomy.py
python examples/06_style_switching.py
figrecipe reproduce 06_style_switching_out/plot_matplotlib.yaml -o 06_style_switching_out/replayed.png
```

The anatomy example saves a labeled PNG and a replay recipe in
`05_style_anatomy_out/`. The switching example saves `plot_scitex` and
`plot_matplotlib` as PNG and YAML pairs in `06_style_switching_out/`. Open
each image at its native size to compare the axes, typography, and legend.
See [Style Reference](https://figrecipe.readthedocs.io/en/latest/style_reference.html)
for the available settings.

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

## Complete figure

Run `python examples/11_complete_figure.py` from the repository root. The
example uses synthetic data to assemble two plots and a native FigRecipe
diagram. It saves the three panel recipes, a 180 × 105 mm PDF, a PNG preview,
and the assembled recipe with its caption in `11_complete_figure_out/`.

```bash
figrecipe reproduce 11_complete_figure_out/complete_figure.yaml -o 11_complete_figure_out/replayed.pdf
```

## Six-field statistical annotations

Install the statistics extra and run the gallery example from the repository root.

```bash
pip install 'figrecipe[scitex]'
python examples/12_six_stat_annotation.py
figrecipe reproduce 12_six_stat_annotation_out/synthetic_six_stat_annotation.yaml -o 12_six_stat_annotation_out/replayed.png
```

The example passes computed statistics to `StatResult` and saves a PNG and
replay recipe in `12_six_stat_annotation_out/`. The data are simulated, with
one independent observation per draw.

## Diagram icons

Run with a previously cached Font Awesome Free pack or a local copy of the
6.7.2 desktop release ZIP.

```bash
python examples/13_diagram_icons.py --archive /path/to/fontawesome-free-6.7.2-desktop.zip
```

Use `--download` to fetch the pinned pack explicitly if it is missing. For
subsequent runs, `python examples/13_diagram_icons.py` uses the verified cache
offline. The general examples runner skips this script because it requires
the icon pack.

The example writes a vector PDF, a YAML recipe with copies of its two icons,
and `icon_credits.txt` in `13_diagram_icons_out/`. Use the credit in the
figure caption and keep the `architecture_icons/` folder with the recipe.

To replay the recipe offline from those copies:

```bash
figrecipe reproduce 13_diagram_icons_out/architecture.yaml -o replay/architecture.pdf
```

Keep `replay/architecture_data/` with the new YAML if you move it.

## Diagram layouts

With FigRecipe installed, run the example from the repository root:

```bash
python examples/09_diagram.py
figrecipe reproduce 09_diagram_out/diagram_tb.yaml -o 09_diagram_out/replayed_tb.png
```

The example writes PNG and YAML pairs to `09_diagram_out/` in your current
directory. Open `diagram_lr.png` for the pipeline and `diagram_tb.png` for
the architecture. The script also demonstrates copying a diagram through
`to_dict()` and `from_dict()`, and replaying a saved recipe in Python.

The gallery shows the PNGs generated by `09_diagram.py`.

Left-to-right pipeline:

<p align="center">
  <img src="../docs/sphinx/generate_images_out/quickstart_diagram_lr.png" alt="Left-to-right pipeline" width="100%"/>
</p>

Top-to-bottom architecture:

<p align="center">
  <img src="../docs/sphinx/generate_images_out/quickstart_diagram_tb.png" alt="Top-to-bottom architecture" width="40%"/>
</p>

## Graph sources

Run `python examples/08_diagram.py` from the repository root with FigRecipe
installed. It writes Mermaid, Graphviz, and YAML sources to `08_diagram_out/`
in your current directory. The pipeline also gets a PNG preview when a local
Mermaid CLI or Graphviz renderer is available.

## Output Directories

The runner puts each example's `*_out/` directory under its run directory.
When run individually, the standalone examples write their `*_out/` directory
in your current directory. Scripts using SciTeX sessions report their output
directory in the session log.

## Requirements

- Python 3.10+
- FigRecipe and SciTeX installed from the repository root with `pip install -e . scitex`. The full runner uses `scitex` for session setup in other examples.
