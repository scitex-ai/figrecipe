CLI Reference
=============

FigRecipe provides a comprehensive command-line interface for working with figures.

Usage
-----

.. code-block:: bash

   figrecipe [COMMAND] [OPTIONS]

Run ``figrecipe --help`` to see all available commands.

Figure Creation
---------------

plot
^^^^

Plot columns from a CSV file. Save the following as ``measurements.csv``.

.. code-block:: text

   time,value
   0,1.0
   1,2.5
   2,2.0

Save this as ``spec.yaml`` in the same directory. The values of ``x`` and
``y`` are column names from the CSV header.

.. code-block:: yaml

   plots:
     - type: line
       id: measurements
       data_file: measurements.csv
       x: time
       y: value
   xlabel: Time (s)
   ylabel: Value

From that directory, run:

.. code-block:: bash

   figrecipe plot spec.yaml -o output.png --save-recipe

   # Options:
   #   -o, --output PATH    Output file path
   #   --dpi INTEGER        DPI for raster output (default: 300)
   #   -f, --format TEXT    eps, jpeg, jpg, pdf, png, svg, tif, or tiff
   #   --style TEXT         Style preset to apply
   #   --save-recipe        Also save the recipe
   #   --show               Display the figure

The command writes ``output.png``, ``output.yaml``, and the plotted data
in ``output_data/``. Use ``output.yaml`` to replay the figure. The recipe keeps
the trace ID, so ``figrecipe extract output.yaml -o exported/`` writes
``exported/measurements.csv``.

``width_mm`` and ``height_mm`` in the specification are the size of the axes, not of
the page.

reproduce
^^^^^^^^^

Reproduce a figure from its saved recipe.

.. code-block:: bash

   figrecipe reproduce recipe.yaml -o reproduced.png
   figrecipe reproduce figure.zip -o reproduced.png
   figrecipe reproduce recipe.yaml -o manuscript.pdf

   # Options:
   #   -o, --output PATH    Output file path
   #   -f, --format TEXT    eps, jpeg, jpg, pdf, png, svg, tif, or tiff
   #   --dpi INTEGER        DPI override (raster uses the saved resolution when available; otherwise 300)
   #   --show               Display the figure interactively

The default output is ``recipe.reproduced.png``. Use a different output
stem from the source recipe because reproduction writes recipe and data
files alongside the exported image. Use ``--show`` alone to preview the figure
without exporting it, or combine it with ``--output`` to save before displaying.

compose
^^^^^^^

Compose recipes, images or bundle folders into a single multi-panel figure. Every
panel keeps the size it was saved with.

.. code-block:: bash

   figrecipe compose panel_a.png panel_b.png -o figure.png

   # Options:
   #   -o, --output PATH    Required output file path
   #   --layout TEXT        Layout: horizontal, vertical, grid
   #   --cols INTEGER       Columns of the grid layout
   #   --dpi INTEGER        DPI for raster output (default: 300)

For panel labels and gaps use ``fr.compose()`` in Python.

gui
^^^

Launch the interactive GUI editor for figure styling. ``gui open`` starts
the server if needed and opens the browser. ``gui serve`` runs in the
foreground. Use ``gui status`` to check it and ``gui stop`` to stop it.

.. code-block:: bash

   figrecipe gui open recipe.yaml

   # Options for gui open and gui serve:
   #   --port INTEGER       Server port (default: 31296)
   #   --host TEXT          Bind address (default: 127.0.0.1)
   #   --dry-run            Print the launch plan without starting the editor
   # Options for gui open only:
   #   --no-browser         Don't open the browser automatically
   #   --desktop            Launch as a desktop window (requires pywebview)

   figrecipe gui status                  # Is a server running? where?
   figrecipe gui stop -y                 # Stop the running server

Image Processing
----------------

convert
^^^^^^^

Convert a recipe or a raster image to another format. Only a recipe gives a vector
figure; PDF and EPS files cannot be read.

.. code-block:: bash

   figrecipe convert figure.yaml -f pdf -o figure.pdf

crop
^^^^

Crop whitespace from figure images.

When a raster crop adds pixels beyond the original image, the new margin
uses the four original corners. The margin stays fully transparent if two
or more corners are fully transparent, or if one corner is fully transparent
and the other three are opaque. Otherwise RGB and grayscale images use the
median of each channel, including alpha if present. Indexed images use the
most frequent corner color including alpha, with transparent colors winning
ties. An unused transparent palette entry does not affect the margin.

.. code-block:: bash

   figrecipe crop figure.png -o cropped.png

   # Options:
   #   -o, --output PATH    Output file path
   #   --margin TEXT        Margin to keep, such as 2mm or 10px (default: 1mm)
   #   --overwrite          Overwrite input file

diff
^^^^

Compare two images and show statistics.

.. code-block:: bash

   figrecipe diff original.png reproduced.png

   # Output: whether they match, and how many pixels differ

A completed comparison exits with status 0 by default. In scripts, add
``--fail-on-mismatch`` to exit with status 1 on a pixel or size mismatch while
still printing the report.

show-hitmap
^^^^^^^^^^^

Generate a hitmap visualization showing differences between images.
For images of different sizes, the hitmap compares only the top-left overlap
and reports both image sizes and the dimensions of that overlap.

.. code-block:: bash

   figrecipe show-hitmap original.png reproduced.png -o diff.png

   # Options:
   #   -o, --output PATH    Output file path

Data & Validation
-----------------

extract
^^^^^^^

Extract plotted data from a recipe file, an image with a same-stem YAML recipe,
an unpacked bundle, or a ZIP containing a YAML recipe.

.. code-block:: bash

   figrecipe extract recipe.yaml -o extracted/
   figrecipe extract figure.png -o extracted/
   figrecipe extract figure.zip -o extracted/

   # Options:
   #   -o, --output PATH    Export directory (YAML default: <stem>_data/)
   #   -f, --format TEXT    csv (default), npz, json
   #   --axes TEXT          Only these axes, such as ax_0_0

Existing files at default export paths are preserved. An explicit
``--output`` directory allows existing exports there to be replaced.

validate
^^^^^^^^

Check that two replays of a recipe agree. This check uses the two replayed
renders for comparison. Use a YAML recipe, ZIP bundle, unpacked bundle
directory, or image with a same-name YAML recipe. An incomplete replay fails
validation even if both renders agree.

.. code-block:: bash

   figrecipe validate recipe.yaml
   figrecipe validate figure.zip

   # Options:
   #   --threshold FLOAT    Finite, non-negative MSE threshold (default: 100)
   #   --strict             Fail on any difference

Use ``figrecipe validate --json recipe.yaml`` to read a completed validation
result in a script. It includes the verdict, MSE, threshold, and any replay
warnings. MSE is ``null`` when it cannot be compared. A failed check still exits
with status 1. Input errors go to standard error.

info
^^^^

Show information about a recipe file, unpacked bundle, or ZIP containing
a YAML recipe.

.. code-block:: bash

   figrecipe info recipe.yaml
   figrecipe info figure.zip

   # Options:
   #   -v, --verbose        Show detailed call information

Diagram
-------

diagram
^^^^^^^

Create and render flowcharts.

.. code-block:: bash

   figrecipe diagram create flow.mmd --type workflow   # write a new diagram file
   figrecipe diagram render flow.mmd flow.png          # make the image
   figrecipe diagram show-presets                      # list the presets
   figrecipe diagram show-backends                     # list what can render

Style & Appearance
------------------

style
^^^^^

Manage figure styles.

.. code-block:: bash

   figrecipe style list              # List available presets
   figrecipe style show PRESET       # Show preset details

To use a style call ``fr.load_style("SCITEX")`` in the script or pass
``figrecipe plot --style SCITEX``. ``figrecipe style apply`` acts on its own process
only.

list-fonts
^^^^^^^^^^

Check font availability.

.. code-block:: bash

   figrecipe list-fonts --check "Arial"   # Check if font is available
   figrecipe list-fonts                   # List available fonts

Integration
-----------

mcp
^^^

MCP (Model Context Protocol) server commands for AI agent integration.

.. code-block:: bash

   figrecipe mcp start               # Start MCP server
   figrecipe mcp list-tools          # List available MCP tools
   figrecipe mcp list-tools -v       # Verbose tool listing
   figrecipe mcp install --claude-code  # Print the block to paste

list-python-apis
^^^^^^^^^^^^^^^^

List available Python API functions.

.. code-block:: bash

   figrecipe list-python-apis

   # Options:
   #   -v, --verbose        Include docstring summaries (-vv for full docstrings)

Utility
-------

Shell completion
^^^^^^^^^^^^^^^^

.. code-block:: bash

   figrecipe print-shell-completion --shell bash     # Print the script
   figrecipe install-shell-completion --shell bash   # Install it

show-version
^^^^^^^^^^^^

Show version information.

.. code-block:: bash

   figrecipe show-version
