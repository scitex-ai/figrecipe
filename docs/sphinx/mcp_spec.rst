MCP Specification Format
========================

FigRecipe provides an MCP (Model Context Protocol) server that allows AI agents to create figures declaratively. This page documents the specification format.

Starting the MCP Server
-----------------------

Install the MCP extra in the Python environment your client will use.

.. code-block:: bash

   python -m pip install "figrecipe[mcp]"
   figrecipe mcp list-tools
   figrecipe mcp install --claude-code

The last command prints a configuration fragment for Claude Code.
The client starts ``figrecipe mcp start`` and communicates with it over
standard input and output (stdio).

For clients configured to launch FastMCP directly, the launch command is
``fastmcp run figrecipe._mcp.server:mcp``.

Basic Specification Structure
-----------------------------

The declarative specification is a dictionary/YAML with these main sections:

.. code-block:: yaml

   # Figure configuration
   figure:
     width_mm: 90             # Axes width in millimetres
     height_mm: 55            # Axes height in millimetres
     facecolor: "white"

   # Plot data (list of plot specifications)
   plots:
     - type: "line"           # Plot type
       x: [1, 2, 3, 4, 5]     # X data
       y: [1, 4, 9, 16, 25]   # Y data
       label: "quadratic"     # Legend label
       color: "blue"          # Line color
       linewidth: 2           # Line width

   # Axis labels and title
   xlabel: "X Axis"
   ylabel: "Y Axis"
   title: "My Plot"

   # Axis limits (optional)
   xlim: [0, 10]
   ylim: [0, 30]

   # Legend configuration
   legend:
     loc: "upper left"
     frameon: true

Set raster export resolution with the ``dpi`` argument to ``plt_plot`` or
the ``--dpi`` option to ``figrecipe plot``.

Plot Types
----------

Line Plot
^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: line
       x: [0, 1, 2, 3, 4]
       y: [0, 1, 4, 9, 16]
       color: "blue"
       linewidth: 2
       linestyle: "-"     # "-", "--", "-.", ":"
       marker: "o"        # "o", "s", "^", "v", etc.
       markersize: 5
       label: "data"

Scatter Plot
^^^^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: scatter
       x: [1, 2, 3, 4, 5]
       y: [2, 4, 1, 5, 3]
       c: [0.1, 0.3, 0.5, 0.7, 0.9]  # Color values
       cmap: "viridis"               # Colormap
       s: 50                         # Marker size
       alpha: 0.8                    # Transparency
       edgecolors: "black"

Bar Plot
^^^^^^^^

.. code-block:: yaml

   plots:
     - type: bar
       x: ["A", "B", "C", "D"]
       height: [10, 20, 15, 25]
       color: "#4682B4"        # Steel blue
       edgecolor: "black"
       width: 0.8
       yerr: [1, 2, 1.5, 2.5]  # Error bars
       capsize: 5

For horizontal bars, ``x`` holds the category labels and ``y`` holds the bar lengths.

.. code-block:: yaml

   plots:
     - type: barh
       x: ["A", "B", "C", "D"]
       y: [10, 20, 15, 25]

Histogram
^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: hist
       x: [1.0, 1.2, 1.5, 1.6, 1.7, 1.9, 2.0, 2.1, 2.3, 2.6, 3.0]
       bins: 4
       color: "blue"
       edgecolor: "white"
       alpha: 0.7
       density: false                 # Normalize to density

Box Plot
^^^^^^^^

.. code-block:: yaml

   plots:
     - type: boxplot
       data: [[1,2,3], [4,5,6], [7,8,9]]  # List of datasets
       labels: ["A", "B", "C"]
       notch: false
       vert: true

Violin Plot
^^^^^^^^^^^

For equal-length groups in a violin plot, put each group in a column.
This example uses columns with values 1–3, 4–6, and 7–9.

.. code-block:: yaml

   plots:
     - type: violinplot
       data:
         - [1, 4, 7]
         - [2, 5, 8]
         - [3, 6, 9]
       positions: [1, 2, 3]
       inner: box
   xticks: [1, 2, 3]

Image/Heatmap
^^^^^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: imshow
       data: [[1,2,3], [4,5,6], [7,8,9]]  # 2D array
       cmap: "viridis"
       aspect: "auto"
       vmin: 0
       vmax: 10
       interpolation: "nearest"

Contour Plot
^^^^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: contourf
       x: [0, 1, 2]  # Column coordinates
       y: [0, 1, 2]  # Row coordinates
       z:
         - [0, 1, 0]
         - [1, 3, 2]
         - [0, 2, 4]
       levels: [0, 1, 2, 3, 4]
       cmap: "coolwarm"

Fill Between
^^^^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: fill_between
       x: [0, 1, 2, 3, 4]
       y1: [0, 1, 2, 1, 0]
       y2: 0                 # Can be scalar or array
       alpha: 0.3
       color: "blue"

With ``data_file``, ``x``, ``y1``, and ``y2`` can name columns in the same CSV.

Error Bar
^^^^^^^^^

.. code-block:: yaml

   plots:
     - type: errorbar
       x: [1, 2, 3, 4, 5]
       y: [10, 20, 15, 25, 18]
       yerr: [1, 2, 1.5, 2, 1.8]
       xerr: [0.5, 0.5, 0.5, 0.5, 0.5]
       fmt: "o"
       capsize: 5

CSV Data Input
--------------

Save this example as ``scatter.yaml``. Set ``x`` and ``y`` to the CSV column names.

.. code-block:: yaml

   plots:
     - type: scatter
       data_file: "experiment_data.csv"
       x: "time_seconds"
       y: "signal_amplitude"

Save this as ``experiment_data.csv`` beside the YAML file.

.. code-block:: text

   time_seconds,signal_amplitude
   0,0.4
   1,1.2
   2,0.8

Run ``figrecipe plot scatter.yaml`` from that directory to create ``scatter.png``.

Statistical Annotations
-----------------------

Set the bracket endpoints to the bar positions with ``x1`` and ``x2``.
The first bracket displays stars for a supplied ``p_value`` between 0 and 1.
Use ``style: p_value`` to show that value as a number. The second bracket
displays the supplied ``text``.

.. code-block:: yaml

   plots:
     - type: bar
       x: [0, 1, 2]
       y: [2, 3, 4]

   stat_annotations:
     - x1: 0
       x2: 1
       y: 4.5
       p_value: 0.003
       style: stars

     - x1: 0
       x2: 2
       y: 5.5
       text: "ns"

Multi-Panel Figures
-------------------

Using Axes Array
^^^^^^^^^^^^^^^^

Count rows and columns from zero. In a one-row, two-column figure,
use row 0 and column 0 or 1.

.. code-block:: yaml

   # Define subplots structure
   figure:
     nrows: 1
     ncols: 2

   # Per-axis specifications
   axes:
     - row: 0
       col: 0
       plots:
         - type: line
           x: [0, 1, 2, 3]
           y: [0, 1, 4, 9]
       xlabel: "X"
       ylabel: "Y"
       xticks: [0, 1, 2, 3]
       yticks: [0, 3, 6, 9]
       title: "Panel A"

     - row: 0
       col: 1
       plots:
         - type: scatter
           x: [1, 2, 3, 4]
           y: [4, 2, 5, 1]
       xticks: [1, 2, 3, 4]
       yticks: [1, 3, 5]
       title: "Panel B"

MCP Tool Reference
------------------

plt_plot
^^^^^^^^

With the FigRecipe MCP extra installed, run this script to call the tool
in-process and write ``fig.png`` and ``fig.yaml`` to the working directory.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           await client.call_tool(
               "plt_plot",
               {
                   "spec": {"plots": [{"type": "line", "x": [0, 1, 2], "y": [0, 1, 4]}]},
                   "output_path": "fig.png",
                   "dpi": 300,
                   "save_recipe": True,
               },
           )


   if __name__ == "__main__":
       asyncio.run(main())

plt_reproduce
^^^^^^^^^^^^^

Run this script in the directory where the previous example saved ``fig.yaml``.
Keep the ``fig_data`` directory beside the recipe. The tool writes ``reproduced.png``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           await client.call_tool(
               "plt_reproduce",
               {
                   "recipe_path": "fig.yaml",
                   "output_path": "reproduced.png",
                   "format": "png",
                   "dpi": 300,
               },
           )


   if __name__ == "__main__":
       asyncio.run(main())

plt_compose
^^^^^^^^^^^

Run this script alongside ``fig.png`` and ``reproduced.png`` from the preceding
examples. It puts the two images side by side in ``combined.png``, labeled A and B.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           await client.call_tool(
               "plt_compose",
               {
                   "sources": ["fig.png", "reproduced.png"],
                   "output_path": "combined.png",
                   "layout": "horizontal",
                   "gap_mm": 5.0,
                   "panel_labels": True,
                   "label_style": "uppercase",
               },
           )


   if __name__ == "__main__":
       asyncio.run(main())

plt_info
^^^^^^^^

Run this script beside ``fig.yaml`` to print its figure size, DPI, axes count,
and recorded calls.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool("plt_info", {"recipe_path": "fig.yaml"})
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

plt_validate
^^^^^^^^^^^^

Run this script beside ``fig.yaml`` to compare two replays of the recipe.
The result gives ``valid`` and the mean squared error (``mse``) between the replays.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool(
               "plt_validate",
               {"recipe_path": "fig.yaml", "mse_threshold": 100.0},
           )
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

plt_crop
^^^^^^^^

Trim whitespace from a PNG such as the previous plot example's ``fig.png``.
The cropped image is saved as ``fig_cropped.png`` with a 1 mm margin around
the content.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           await client.call_tool(
               "plt_crop",
               {
                   "input_path": "fig.png",
                   "output_path": "fig_cropped.png",
                   "margin_mm": 1.0,
               },
           )


   if __name__ == "__main__":
       asyncio.run(main())

plt_extract_data
^^^^^^^^^^^^^^^^

Read the plotted values from the earlier example's ``fig.yaml``. Keep
``fig_data/`` beside the recipe. The script prints a JSON object keyed by
plot call ID, with ``x`` and ``y`` arrays for each line.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool(
               "plt_extract_data",
               {"recipe_path": "fig.yaml"},
           )
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

plt_list_styles
^^^^^^^^^^^^^^^

Print the style preset names and their count. FigRecipe ships ``MATPLOTLIB``
and ``SCITEX``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool("plt_list_styles")
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

plt_get_plot_types
^^^^^^^^^^^^^^^^^^

Print the accepted plot type names under ``plot_types`` and browse them by
``categories``. The ``mapping`` field shows which plotting method each name
uses. For example, ``line`` uses ``plot``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool("plt_get_plot_types")
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

Diagram Tools
-------------

diagram_create
^^^^^^^^^^^^^^

Compile a two-step workflow to Mermaid and Graphviz DOT. The script
prints both source strings in JSON. To use a YAML file instead, pass
``spec_path`` in place of ``spec_dict``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       spec = {
           "nodes": [
               {"id": "collect", "label": "Collect data"},
               {"id": "plot", "label": "Plot results"},
           ],
           "edges": [{"source": "collect", "target": "plot"}],
       }
       async with Client(mcp) as client:
           result = await client.call_tool("diagram_create", {"spec_dict": spec})
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

diagram_render
^^^^^^^^^^^^^^

Save the two-step workflow as ``diagram.png``. The ``auto`` backend
requires Mermaid CLI or Graphviz installed locally. The script prints
the output path and render status as JSON.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       spec = {
           "nodes": [
               {"id": "collect", "label": "Collect data"},
               {"id": "plot", "label": "Plot results"},
           ],
           "edges": [{"source": "collect", "target": "plot"}],
       }
       async with Client(mcp) as client:
           result = await client.call_tool(
               "diagram_render",
               {
                   "spec_dict": spec,
                   "output_path": "diagram.png",
                   "format": "png",
                   "backend": "auto",
               },
           )
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

diagram_compile_mermaid
^^^^^^^^^^^^^^^^^^^^^^^

Save the following as ``diagram.yaml`` before running either export example.

.. code-block:: yaml

   nodes:
     - id: collect
       label: Collect data
     - id: plot
       label: Plot results
   edges:
     - source: collect
       target: plot

The script reads ``diagram.yaml`` and saves the source as ``diagram.mmd``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool(
               "diagram_compile_mermaid",
               {"spec_path": "diagram.yaml", "output_path": "diagram.mmd"},
           )
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

diagram_compile_graphviz
^^^^^^^^^^^^^^^^^^^^^^^^

The script reads ``diagram.yaml`` and saves the source as ``diagram.dot``.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool(
               "diagram_compile_graphviz",
               {"spec_path": "diagram.yaml", "output_path": "diagram.dot"},
           )
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

diagram_list_presets
^^^^^^^^^^^^^^^^^^^^

Print the diagram preset names and descriptions under ``presets``, along
with their ``count``. For example, ``workflow`` describes a left-to-right process.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool("diagram_list_presets")
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

diagram_get_backends
^^^^^^^^^^^^^^^^^^^^

Check which local renderer is available before running ``diagram_render``.
The ``backends`` object gives each renderer's ``available`` status, supported
``formats``, and ``install`` instructions. The response also includes
``available_count`` and ``total_count``. The ``mermaid.ink`` entry describes
an online service.

.. code-block:: python

   import asyncio

   from fastmcp import Client

   from figrecipe._mcp.server import mcp


   async def main():
       async with Client(mcp) as client:
           result = await client.call_tool("diagram_get_backends")
           print(result.content[0].text)


   if __name__ == "__main__":
       asyncio.run(main())

All MCP Tools Summary
---------------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Tool
     - Description
   * - **plt_plot**
     - Create figure from declarative spec
   * - **plt_reproduce**
     - Reproduce figure from recipe
   * - **plt_compose**
     - Combine multiple figures
   * - **plt_info**
     - Get recipe information
   * - **plt_validate**
     - Validate reproduction fidelity
   * - **plt_crop**
     - Crop whitespace from image
   * - **plt_extract_data**
     - Extract plotted data arrays
   * - **plt_list_styles**
     - List style presets
   * - **plt_get_plot_types**
     - Get supported plot types
   * - **diagram_create**
     - Create diagram from spec
   * - **diagram_render**
     - Render diagram to image
   * - **diagram_compile_mermaid**
     - Compile to Mermaid format
   * - **diagram_compile_graphviz**
     - Compile to Graphviz format
   * - **diagram_list_presets**
     - List diagram presets
   * - **diagram_get_preset**
     - Get preset configuration
   * - **diagram_get_backends**
     - Check backend availability
   * - **diagram_split**
     - Split large diagram into parts
   * - **diagram_get_paper_modes**
     - Get paper layout modes
