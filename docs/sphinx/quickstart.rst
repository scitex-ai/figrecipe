Quick Start
===========

Creating Your First Reproducible Figure
---------------------------------------

FigRecipe wraps matplotlib with automatic recording. Use the standard matplotlib API:

.. code-block:: python

    import figrecipe as fr
    import numpy as np

    # Create figure with recording
    fig, ax = fr.subplots()

    # Use standard matplotlib methods
    x = np.linspace(0, 2 * np.pi, 100)
    ax.plot(x, np.sin(x), label="sin(x)", color="blue", id="sine")
    ax.plot(x, np.cos(x), label="cos(x)", color="red", id="cosine")

    ax.set_xlabel("X (radians)")
    ax.set_ylabel("Y")
    ax.set_title("Trigonometric Functions")
    ax.legend()

    # Save creates trig_plot.png, trig_plot.yaml, and trig_plot_data/*.csv.
    fr.save(fig, "trig_plot.png")

.. image:: _static/quickstart_trig.png
   :width: 400px
   :align: center
   :alt: Trigonometric plot example

Bundle Format (Recommended for Sharing)
---------------------------------------

For sharing reproducible figures, use the **ZIP bundle format**:

.. code-block:: python

    import figrecipe as fr
    import numpy as np

    fig, ax = fr.subplots()
    x = np.array([1, 2, 3, 4, 5])
    y = x ** 2
    ax.scatter(x, y, id="data")
    ax.set_title("Quadratic Data")

    # Save as self-contained ZIP bundle
    fr.save_bundle(fig, "figure.zip", save_hitmap=True)

.. image:: _static/quickstart_bundle.png
   :width: 400px
   :align: center
   :alt: Bundle format example

**Bundle Structure:**

::

    figure.zip
    └── figure/
        ├── spec.json         # WHAT to plot (semantic specification)
        ├── style.json        # HOW it looks (colors, fonts, sizes)
        ├── data.csv          # Source data table
        ├── recipe.yaml       # Reproducible figure recipe
        ├── recipe_data/      # Arrays referenced by the recipe
        └── exports/
            ├── figure.png
            └── figure_hitmap.png

**Load and Reproduce from Bundle:**

.. code-block:: python

    # Load components separately
    spec, style, data = fr.load_bundle("figure.zip")

    # Or reproduce directly
    fig, ax = fr.reproduce("figure.zip")

Older ZIPs without a YAML recipe can draw
traces from multiple panels into one. Look for the original figure under
``exports/``. To reproduce its editable panel layout, use a bundle containing
``recipe.yaml`` or the original YAML recipe and its data.

Saving Figures
--------------

All three save methods are equivalent for RecordingFigures:

.. code-block:: python

    # These produce identical output (same DPI, crop, recipe):
    fr.save(fig, "plot.png")       # Explicit API
    fig.savefig("plot.png")        # Delegates to fr.save()

    # In a @stx.session context:
    stx.io.save(fig, "plot.png")   # SciTeX universal I/O

Use whichever style you prefer — they all go through the same pipeline
with style-based DPI, auto-crop, and recipe generation.

The recipe records the live layout engine and subplot margins at save time.
Changes made after figure creation with ``tight_layout()``,
``set_layout_engine()``, or ``subplots_adjust()`` therefore reach reproduction.

.. warning::

    Never bypass the wrapper with ``fig.fig.savefig()`` — that accesses
    the raw matplotlib figure and skips DPI, crop, and recipe logic.

Output Files
------------

FigRecipe creates different outputs depending on format:

**PNG/YAML format** (for development):

::

    plot.png               # The figure image
    plot.yaml              # Recipe for reproduction
    plot_data/             # Data CSV files

**ZIP bundle** (for sharing):

::

    plot.zip               # Self-contained bundle with all data

Reproducing a Figure
--------------------

Keep ``trig_plot_data/`` next to ``trig_plot.yaml`` when moving or copying
the recipe. Recreate the figure from its recipe:

.. code-block:: python

    import figrecipe as fr

    # From YAML recipe
    fig, ax = fr.reproduce("trig_plot.yaml")

    # Save the replay under a new name.
    fr.save(fig, "reproduced.png")

    # From ZIP bundle
    fig, ax = fr.reproduce("figure.zip")

    # Optionally modify and save again
    ax.set_title("Modified Title")
    fr.save(fig, "modified.png")

CLI Commands
------------

FigRecipe provides a comprehensive CLI:

.. code-block:: bash

    # Show help
    figrecipe --help

    # Reproduce a figure
    figrecipe reproduce trig_plot.yaml -o reproduced.png

    # Check that two replays agree
    figrecipe validate trig_plot.yaml

    # Compare the replay with the saved original
    figrecipe diff trig_plot.png reproduced.png

    # Export one CSV per trace
    figrecipe extract trig_plot.yaml -o exported/

    # Launch GUI editor
    figrecipe gui open trig_plot.yaml

The export writes ``exported/sine.csv`` and ``exported/cosine.csv`` using the
trace IDs in the first example.

``figrecipe validate`` compares two replays of the recipe.
``figrecipe diff`` compares the original and replayed images. For this command,
``Comparison: MATCH`` means their dimensions and RGB values agree.

MCP Server for AI Agents
------------------------

Install the MCP extra in the Python environment your client will use.

.. code-block:: bash

   python -m pip install "figrecipe[mcp]"
   figrecipe mcp list-tools
   figrecipe mcp install --claude-code

The last command prints a configuration fragment for Claude Code.
The client starts ``figrecipe mcp start`` and communicates with it over
standard input and output (stdio).

Statistical Annotations
-----------------------

Add significance brackets:

.. code-block:: python

    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.bar(["Control", "Treatment"], [10, 15], yerr=[1, 1.5])

    # Add significance annotation
    ax.add_stat_annotation(
        x1=0, x2=1,
        p_value=0.01,
        style="stars"  # Shows **
    )

    fr.save(fig, "stats_plot.png")

Multi-Panel Composition
-----------------------

Compose multiple figures:

.. code-block:: python

    import figrecipe as fr

    # Create individual panels
    fig1, ax1 = fr.subplots()
    ax1.plot([1, 2, 3], [1, 4, 9])
    fr.save(fig1, "panel_a.png")

    fig2, ax2 = fr.subplots()
    ax2.bar(["A", "B"], [10, 15])
    fr.save(fig2, "panel_b.png")

    # Compose into multi-panel figure
    fig, axes = fr.compose(
        layout=[["A", "B"]],
        sources={"A": "panel_a.yaml", "B": "panel_b.yaml"},
        panel_labels=True,
    )
    fr.save(fig, "composed.png")

Box-and-Arrow Diagrams
-----------------------

Create publication-quality diagrams with mm-based coordinates. Use ``gap_mm`` for automatic flex layout:

.. code-block:: python

    import figrecipe as fr

    fr.load_style("SCITEX")
    d = fr.Diagram(title="EEG Pipeline", gap_mm=10)
    d.add_box("raw", "Raw EEG", subtitle="64 ch", shape="cylinder", width_mm=40)
    d.add_box("filter", "Bandpass", subtitle="0.5-45 Hz", emphasis="primary")
    d.add_box("ica", "ICA", subtitle="Artifact removal", emphasis="primary")
    d.add_arrow("raw", "filter")
    d.add_arrow("filter", "ica")

    d.save("pipeline.png")  # auto-crops and saves a recipe and debug image

Containers group boxes with automatic layout:

.. code-block:: python

    d = fr.Diagram(title="System", gap_mm=10)
    d.add_box("a", "Module A", emphasis="primary")
    d.add_box("b", "Module B", emphasis="primary")
    d.add_container("core", title="Core", children=["a", "b"], direction="row")
    d.add_box("out", "Output", shape="document", emphasis="muted")
    d.add_arrow("core", "out")
    d.save("system.png")

Auto-Fix & Save Options
^^^^^^^^^^^^^^^^^^^^^^^^

``auto_fix=True`` resolves layout violations automatically:

.. code-block:: python

    fig, ax = d.render(auto_fix=True)

    # d.save() is the primary API — renders, auto-crops, and saves all artifacts:
    d.save("out.png", watermark=True)  # stamps "Plotted by FigRecipe"

Output files from ``d.save()``:

- ``out.png`` — Auto-cropped diagram
- ``out.yaml`` — Recipe for reproduction
- ``out_hitmap.png`` — Click-target regions for GUI editing when ``save_hitmap=True``
- ``out_debug.png`` — Debug overlay with positions and anchors

Shapes & Anchors
^^^^^^^^^^^^^^^^^

**Shapes**: ``rounded`` (default), ``box``, ``stadium``, ``cylinder``, ``document``, ``file``, ``codeblock``.

**Anchors**: ``top``, ``bottom``, ``left``, ``right``, ``top-left``, ``top-right``, ``bottom-left``, ``bottom-right``, ``center``, ``auto``. Aliases (``n``/``s``/``e``/``w``, ``tl``/``br``) are normalized.

Diagram Validation Rules
^^^^^^^^^^^^^^^^^^^^^^^^

All rules are enforced on render. Failed figures are saved with ``_FAILED`` suffix.

.. list-table::
   :header-rows: 1
   :widths: 10 50 20

   * - Rule
     - Check
     - Severity
   * - W
     - Width exceeds 185 mm (double-column max)
     - Warning
   * - R1
     - Container must enclose all children
     - Error
   * - R2
     - No two boxes may overlap
     - Error
   * - R3
     - Container title must clear children (5 mm zone)
     - Warning
   * - R4
     - Box text must fit within padded inner area
     - Warning
   * - R5
     - Text-to-text margin >= 2 mm
     - Error
   * - R6
     - Text-to-edge margin >= 2 mm
     - Error
   * - R7
     - Arrow visible-length ratio >= 90%
     - Error
   * - R8
     - Curved-arrow label on same side as arc
     - Error
   * - R9
     - All elements within canvas bounds
     - Error
   * - R10
     - Rendered text must fit within its own box's padded width
     - Error
   * - R11
     - Icons must fit their placement
     - Error
