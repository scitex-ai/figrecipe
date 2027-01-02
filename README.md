# FigRecipe (<code>figrecipe</code>)

<p align="center">
  <a href="https://scitex.ai">
    <img src="https://raw.githubusercontent.com/scitex-ai/figrecipe/v0.58.0/docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="80">
  </a>
</p>

<p align="center"><b>Reproducible scientific figures as first-class objects: recipe, data and style saved with every plot.</b></p>

<p align="center">
  <a href="https://figrecipe.readthedocs.io/">Full Documentation</a> · <code>python -m pip install figrecipe</code>
</p>

<!-- scitex-badges:start -->
<p align="center">
  <a href="https://pypi.org/project/figrecipe/"><img src="https://img.shields.io/pypi/v/figrecipe?label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/figrecipe/"><img src="https://img.shields.io/pypi/pyversions/figrecipe?label=python" alt="python"></a>
  <a href="https://figrecipe.readthedocs.io/"><img src="https://img.shields.io/readthedocs/figrecipe?label=docs" alt="docs"></a>
</p>
<p align="center">
  <a href="https://github.com/scitex-ai/figrecipe/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/scitex-ai/figrecipe/ci.yml?branch=develop&label=tests" alt="tests"></a>
  <a href="https://codecov.io/gh/scitex-ai/figrecipe"><img src="https://img.shields.io/codecov/c/github/scitex-ai/figrecipe/develop?label=cov" alt="cov"></a>
</p>
<!-- scitex-badges:end -->

---

## Problem and Solution

| # | Problem | Solution |
|---|---------|----------|
| 1 | **Figures drift from data** — a PNG alone cannot recover the plotted values. | **Recipe + data + image together** — `fr.save(fig, "figure.png")` saves the plot and checks the replay against the original within a tolerance. |
| 2 | **Costly restyling** — changing fonts, colours or layout rebuilds the figure from scratch. | **Replay from the recipe** — `fr.reproduce("figure.yaml")` rebuilds the figure without the analysis code; the GUI editor restyles it in place. |
| 3 | **Inch-based sizing** — journals specify millimetres, but matplotlib sizes figures in inches and fractions. | **Native mm layout** — `fr.subplots(axes_width_mm=..., axes_height_mm=...)` and `fr.compose(..., canvas_size_mm=...)` place axes and panels in millimetres. |

## Installation

Use Python 3.10 or newer. Install into the Python environment where you will
run the examples.

```bash
python -m pip install figrecipe
```

<details>
<summary>Requirements and frontend debugging</summary>

For all optional features, including desktop and development tools, use
`python -m pip install "figrecipe[all]"`. The core package requires
`scitex-sdk>=0.5.36`. The developer extra requires
`scitex-dev>=0.62.16` and `scitex-logging>=0.2.5`.

On Python 3.10, a failed recipe save in a hosted project can leave its new
data directory behind. Automatic rollback of that directory requires
Python 3.11 or newer.

The frontend build pins SDK source version 0.5.35. Production source maps
carry paths and mappings. To debug with source, use the matching checkout
or source distribution and the pinned SDK source.

</details>

## Quick Start

Save this script as `make_figure.py`.

```python
import figrecipe as fr
import numpy as np

x = np.linspace(0, 2 * np.pi, 100)

fig, ax = fr.subplots()
ax.plot(x, np.sin(x), id="sine")
ax.set_xlabel("Phase (rad)")
ax.set_ylabel("Amplitude")
fr.save(fig, "figure.png")
```

```bash
python make_figure.py
```

The script writes the image `figure.png`, the recipe `figure.yaml`, and the
plotted data in `figure_data/`.

### Replay the recipe

Keep `figure_data/` beside `figure.yaml`. From the directory containing the
recipe, run this command to write `replayed.png`.

```bash
figrecipe reproduce figure.yaml -o replayed.png
```

In Python, `fr.reproduce("figure.yaml")` returns the figure and axes.

Use `figrecipe diff figure.png replayed.png` to compare the original and
replayed images. `figrecipe validate figure.yaml` checks that two replays
of the recipe agree.

### Export the plotted data as CSV

```bash
figrecipe extract figure.yaml -o exported/
```

Open `exported/sine.csv` for the `x` and `y` values. The filename comes from
`id="sine"` in the plot call.

### Export a PDF for a manuscript

```bash
figrecipe reproduce figure.yaml -o manuscript.pdf
```

The output extension selects PDF. Reproduction also writes a recipe and
data for the new output, so give the PDF a different stem from the source
recipe. Use `manuscript.pdf` in the manuscript and keep `figure.yaml` with
`figure_data/` to reproduce the original plot.

### Optional editor

Install the editor extra before opening the saved recipe in your browser.

```bash
python -m pip install "figrecipe[editor]"
figrecipe gui open figure.yaml
```

From Python, use `fr.gui("figure.yaml", port=31296)`.

### Stable recipe bytes

Set [`SOURCE_DATE_EPOCH`](https://reproducible-builds.org/specs/source-date-epoch/)
to a fixed value before running your plotting script. With the same data,
settings, and environment, rerunning the script with that value writes
byte-identical YAML. Saving a figure loaded with `fr.reproduce` can change
the recipe bytes even when the rendered image matches.

<p align="center">
  <img src="https://raw.githubusercontent.com/scitex-ai/figrecipe/v0.58.0/examples/10b_figrecipe_concept_diagram_fixed_out/figrecipe_concept.png" alt="FigRecipe: recipe, data and style as figure attributes" width="100%"/>
</p>

<p align="center"><sub><b>Figure 1.</b> FigRecipe keeps recipe, data and style as attributes of every figure (drawn with <code>figrecipe.Diagram</code>).</sub></p>

## Architecture

```mermaid
flowchart LR
    code["fr.subplots()<br/>ax.plot(..., id=...)"] --> rec["Recording wrappers<br/>(calls + data)"]
    rec -->|fr.save| out[("figure.png<br/>figure.yaml<br/>figure_data/*.csv")]
    out -->|fr.reproduce| fig["Replayed figure"]
    out -->|fr.compose| comp["Multi-panel figure"]
    out -->|fr.gui| gui["GUI editor"]
```

<p align="center"><sub><b>Figure 2.</b> Plot calls are recorded, saved as image + recipe + data, and replayed, composed or edited from the recipe.</sub></p>

**What this package owns:** the figure recorder, the YAML recipe format and its data files, mm-based layout and composition, the box-and-arrow `Diagram` system, style presets and the GUI editor (standalone, or embedded in SciTeX Cloud through `scitex-sdk`).

### Styling

The default `SCITEX` preset uses millimetres for geometry and points for font sizes.

```python
fr.load_style("SCITEX")           # publication defaults
fig, ax = fr.subplots(axes_width_mm=60, axes_height_mm=40, margin_left_mm=15)
```

Use `SCITEX_DARK` or `MATPLOTLIB` as the preset name to change the style of
figures you create afterwards.

<p align="center">
  <img src="https://raw.githubusercontent.com/scitex-ai/figrecipe/v0.58.0/docs/scitex_style_anatomy_out/scitex_style_anatomy.jpg" alt="SCITEX style anatomy" width="100%"/>
</p>

<p align="center"><sub><b>Figure 3.</b> SCITEX controls layout and line dimensions in millimetres.</sub></p>

### GUI editor

The editor adjusts a figure visually and saves the change back to its recipe.
The Data page supports [direct entry in an editable worksheet](https://github.com/scitex-ai/figrecipe/blob/v0.58.0/docs/data-worksheet.md),
CSV import and plotting from selected columns.

<p align="center">
  <img src="https://raw.githubusercontent.com/scitex-ai/figrecipe/v0.58.0/docs/figrecipe-gui-demo.png" alt="FigRecipe GUI editor" width="100%"/>
</p>

<p align="center"><sub><b>Figure 4.</b> GUI editor for precise visual adjustments.</sub></p>

### Diagrams

Box-and-arrow diagrams with mm coordinates and layout validation; Figure 1 was drawn this way.

```python
import figrecipe as fr

fr.load_style("SCITEX")
d = fr.Diagram(title="EEG Pipeline", gap_mm=10)
d.add_box("raw", "Raw EEG", subtitle="64 ch", emphasis="muted", shape="cylinder")
d.add_box("filter", "Bandpass", subtitle="0.5-45 Hz", emphasis="primary")
d.add_arrow("raw", "filter")
d.save("pipeline.png")  # -> pipeline.png + pipeline.yaml + pipeline_debug.png
```

Shapes, containers and the validation rules are in the
[diagram skill](https://github.com/scitex-ai/figrecipe/blob/v0.58.0/src/figrecipe/_skills/figrecipe/07_diagram.md).

### Migrating from matplotlib

Change the import and give each plot call an `id`:

```python
import figrecipe as fr

fig, ax = fr.subplots()           # was: plt.subplots()
ax.plot(x, y, id="my_trace")
fr.save(fig, "fig.png")           # -> fig.png + fig.yaml + fig_data/
```

The scitex-dev linter flags matplotlib patterns that break mm layout or
provenance (see [Lint Rules](#lint-rules)).

## Four Interfaces

<details open>
<summary><strong>Python API</strong> — <code>import figrecipe as fr</code></summary>

<br>

```python
import figrecipe as fr

fig, ax = fr.subplots()
ax.plot([0, 1, 2], [1, 3, 2], id="measurements")
fr.save(fig, "figure.plt.zip")
```

Send `figure.plt.zip`. The recipient can replay it in a new Python session.

```python
import figrecipe as fr

fig, ax = fr.reproduce("figure.plt.zip")
```

From the directory containing the ZIP, replay it to an image and check that
two replays agree:

```bash
figrecipe reproduce figure.plt.zip -o received.png
figrecipe validate figure.plt.zip
```

Use `fr.compose()` to arrange saved panels and `ax.add_stat_annotation()` to
annotate statistical comparisons.

**[Full API reference](https://figrecipe.readthedocs.io/en/latest/api/figrecipe.html)**

</details>

<details>
<summary><strong>CLI</strong> — <code>figrecipe</code></summary>

<br>

```bash
figrecipe reproduce figure.yaml               # recreate a figure from its recipe
figrecipe validate figure.yaml                # replay twice and compare
figrecipe extract figure.yaml -o exported/    # plotted data as CSV
figrecipe compose a.yaml b.yaml -o combined.png
figrecipe crop figure.png
figrecipe info figure.yaml
figrecipe gui open figure.png                 # visual editor
```

Run `figrecipe --help` or `figrecipe <command> --help` for options.
**[Full CLI reference](https://figrecipe.readthedocs.io/en/latest/cli_reference.html)**

</details>

<details>
<summary><strong>MCP Server</strong> — <code>figrecipe mcp start</code></summary>

<br>

Agents create, compose, crop and validate figures through the
[Model Context Protocol](https://modelcontextprotocol.io/).

Install the MCP extra in the Python environment your client will use.

```bash
python -m pip install "figrecipe[mcp]"
figrecipe mcp list-tools
figrecipe mcp install --claude-code
```

The last command prints a configuration fragment for Claude Code.
The client starts `figrecipe mcp start` and communicates with it over
standard input and output (stdio).

**[Full MCP specification](https://figrecipe.readthedocs.io/en/latest/mcp_spec.html)**

</details>

<details>
<summary><strong>Skills</strong> — <code>figrecipe dev skills list</code></summary>

<br>

Workflow pages for agents: quick start, plot types, composition, styles,
bundles, diagrams and the figure-preparation playbook. Read one with
`figrecipe dev skills get <name>`; start at
[SKILL.md](https://github.com/scitex-ai/figrecipe/blob/v0.58.0/src/figrecipe/_skills/figrecipe/SKILL.md).

</details>

## Lint Rules

figrecipe contributes the `figure` plugin to the scitex-dev linter (entry point
`scitex_dev.linter.plugins`): rules `STX-FM*` (inch sizing, `tight_layout`,
`bbox_inches="tight"`, raw `savefig`, …), `STX-P*` (plot calls without
provenance) and `STX-FIG*`. List them with `scitex-dev linter list-rules-all`.

## SciTeX Ecosystem

```mermaid
flowchart LR
    sdk["scitex-sdk"] -->|app runtime + UI components| fr["<b>figrecipe</b>"]
    fr -->|same module under another name| plt["scitex-plt"]
    fr -->|save_bundle / load<br/>for .plt.zip, .fig.zip| io["scitex-io"]
    fr -->|recipe + data files<br/>optional, inside @stx.session| clew["scitex-clew"]
    fr -->|linter plugin, skills, docs<br/>entry points| dev["scitex-dev"]
```

<p align="center"><sub><b>Figure 5.</b> figrecipe and the packages it is most often used with.</sub></p>

- **scitex-sdk** owns the app runtime and shared UI (`scitex_sdk.app`, `scitex_sdk.ui`); figrecipe owns its editor templates and behaviour, and registers itself on the `scitex.apps` and `scitex.apis` entry points.
- **scitex-plt** is a thin alias: `import scitex_plt` resolves to the figrecipe module, and its `scitex-plt` command runs the figrecipe CLI.
- **scitex-io** owns file dispatch; when figrecipe is installed, `stx.io.save` / `stx.io.load` route `.plt.zip` and `.fig.zip` to `figrecipe.save_bundle` and `figrecipe.load`.
- **scitex-clew** owns provenance. When clew is installed and a `@stx.session` is active, figrecipe records the recipe and data files it writes and reads, so composed figures link back to their panels; without clew this is a no-op.
- **scitex-dev** runs the linter and the skill and docs tooling; figrecipe registers on `scitex_dev.linter.plugins`, `scitex_dev.skills` and `scitex_dev.docs`.

## Part of SciTeX

`figrecipe` is part of [**SciTeX**](https://scitex.ai).

The SciTeX system follows the Four Freedoms for Scientific Research below, inspired by [the Free Software Definition](https://www.gnu.org/philosophy/free-sw.en.html):

>Four Freedoms for Scientific Research
>
>0. The freedom to **run** your research anywhere — your machine, your terms.
>1. The freedom to **study** how every step works — from raw data to final manuscript.
>2. The freedom to **redistribute** your workflows, not just your papers.
>3. The freedom to **modify** any module and share improvements with the community.
>
>AGPL-3.0 — because we believe research infrastructure deserves the same freedoms as the software it runs on.

---

<p align="center">
  <a href="https://scitex.ai" target="_blank"><img src="https://raw.githubusercontent.com/scitex-ai/figrecipe/v0.58.0/docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="40"/></a>
</p>
