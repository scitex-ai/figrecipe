<table width="100%">
<tr>
<td width="75%"><h1>FigRecipe</h1></td>
<td align="right"><a href="https://scitex.ai"><strong>SciTeX</strong><br>scitex.ai</a></td>
</tr>
</table>

Save a Python plot with its recipe, a file of drawing instructions, and the data needed to draw it again. SciTeX is a collection of tools for research workflows.

## Quick Start

1. Activate a Python 3.10+ environment in a folder you can write to.
2. Install with <code>pip install figrecipe</code>.
3. Save the example as <code>figure-demo.py</code> and run <code>python figure-demo.py</code>.

```python
import figrecipe as fr
import numpy as np

x = np.linspace(0, 2 * np.pi, 100)
fig, ax = fr.subplots()
ax.plot(x, np.sin(x), id="sine", color="blue")
fr.save(fig, "figure.png")
```

The terminal log shows <code>Reproducibility Validation: PASSED</code> when an image redrawn from the saved recipe and data passes the pixel comparison against the original rendering.

If Arial is unavailable, FigRecipe reports that it uses a substitute font.

Tested with 0.58.0.

## Redraw the plot and change its color

Keep <code>figure.yaml</code> and the two CSV files in <code>figure_data/</code> together. Save the next block as <code>redraw.py</code> beside <code>figure.yaml</code> and run <code>python redraw.py</code> to export an orange PNG with the same data.

```python
import figrecipe as fr

figure, axes = fr.reproduce("figure.yaml")
axes.lines[0].set_color("orange")
figure.savefig("figure-orange.png", save_recipe=False)
```

<table width="100%">
<tr>
<td align="center" width="50%"><a href="docs/gallery/figrecipe-original.png"><img src="docs/gallery/figrecipe-original.png" alt="The original blue sine wave"></a><br>Saved plot</td>
<td align="center" width="50%"><a href="docs/gallery/figrecipe-orange.png"><img src="docs/gallery/figrecipe-orange.png" alt="The same sine wave in orange"></a><br>Redrawn plot</td>
</tr>
</table>

## Use FigRecipe with Claude Code

With Claude Code installed, run these commands in your Python environment to connect its [FigRecipe plotting tools](https://github.com/scitex-ai/figrecipe/blob/v0.58.0/README.md#L186-L195).

```sh
pip install "figrecipe[mcp]"
claude mcp add figrecipe -- figrecipe mcp start
```

FigRecipe is licensed under the GNU Affero General Public License, version 3 only.
