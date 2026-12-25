Style Reference
===============

FigRecipe supports customizable styles for publication-ready figures. This page documents the style parameters and their defaults.

Styles in the editor
--------------------

Save a YAML file such as ``journal.yaml`` under
``<project>/.scitex/figrecipe/styles/``. Open a figure and choose
**Journal** from the **Theme** menu. A style file can contain just the
settings that differ from the SCITEX preset. For example:

.. code-block:: yaml

   axes:
     width_mm: 55

The standalone editor also lists styles from
``~/.scitex/figrecipe/styles/`` (or ``$SCITEX_DIR/figrecipe/styles/``).
A project file takes precedence when two files have the same name. In
Hub, custom styles come from the selected project. Existing figures
keep their saved style until you select another one.

Style Anatomy
-------------

The following diagram shows all configurable style parameters on a figure:

.. figure:: /_static/scitex_style_anatomy.jpg
   :alt: SciTeX Style Anatomy
   :width: 100%
   :align: center

   SciTeX style anatomy — all configurable parameters annotated on six plot types.

Style Parameters
----------------

Figure Settings
^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``dpi``
     - 300
     - Output resolution in dots per inch
   * - ``format``
     - pdf
     - Default output format (png, pdf, svg)
   * - ``facecolor``
     - white
     - Figure background color

Axes Settings
^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``axes_size_mm``
     - [40, 28]
     - Default axes size in millimeters [width, height]
   * - ``axes_linewidth_mm``
     - 0.2
     - Axes border thickness in mm

Labels and Title
^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``title_pt``
     - 8
     - Title font size in points
   * - ``title_pad``
     - 4
     - Title padding from axes in points
   * - ``axis_label_pt``
     - 7
     - Axis label font size in points
   * - ``axis_label_pad``
     - 2
     - Axis label padding in points

Ticks
^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``tick_label_pt``
     - 7
     - Tick label font size in points
   * - ``tick_length_mm``
     - 0.8
     - Major tick length in mm
   * - ``tick_width_mm``
     - 0.2
     - Tick line width in mm
   * - ``tick_direction``
     - out
     - Tick direction (in, out, inout)
   * - ``n_ticks``
     - 3-4
     - Target number of major ticks per axis
   * - ``minor_tick_color``
     - 0.25
     - Minor tick label color (gray value)

Lines and Markers
^^^^^^^^^^^^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``linewidth_mm``
     - 0.8
     - General default line width in mm (``ax.plot``, KDE, single lines)
   * - ``signal_linewidth_mm``
     - 0.12
     - Dense signal traces; opt in with ``lw="signal"``
   * - ``trace_mm``
     - 0.12
     - Back-compat alias of ``signal_linewidth_mm``
   * - ``scatter_mm``
     - 0.8
     - Default marker size in mm
   * - ``marker_edge``
     - none
     - Marker edge style

Legend
^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``legend_pt``
     - 6
     - Legend font size in points
   * - ``legend_frameon``
     - false
     - Whether to show legend frame

Spines
^^^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``spine_width_mm``
     - 0.2
     - Spine line width in mm
   * - ``spine_visible``
     - [bottom, left]
     - Which spines are visible (top/right hidden by default)

Grid
^^^^

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Parameter
     - Default
     - Description
   * - ``grid``
     - false
     - Whether to show grid
   * - ``grid_linestyle``
     - --
     - Grid line style
   * - ``grid_linewidth``
     - 0.5
     - Grid line width
   * - ``grid_color``
     - 0.25
     - Grid color (gray value)

Loading Styles
--------------

Python API
^^^^^^^^^^

.. code-block:: python

   import figrecipe as fr

   # Load a preset style
   fr.load_style("SCITEX")

   # List available presets
   presets = fr.list_presets()
   print(presets)

   # Plain matplotlib. fr.unload_style() is not enough: the next
   # fr.subplots() loads SCITEX again.
   fr.load_style("MATPLOTLIB")

Available Presets
^^^^^^^^^^^^^^^^^

- ``MATPLOTLIB`` - Plain matplotlib, without sizes in mm
- ``SCITEX`` - Publication-ready scientific style (recommended)
- ``SCITEX_DARK`` - Dark mode variant

Custom Styles
^^^^^^^^^^^^^

Change single values for one figure with a dictionary. The names are the keys of
``fr.SCITEX_STYLE``:

.. code-block:: python

   fig, ax = fr.subplots(
       axes_width_mm=60,
       axes_height_mm=40,
       style={"title_font_size_pt": 10, "axis_font_size_pt": 8},
   )

For a style of your own copy ``figrecipe/styles/presets/SCITEX.yaml``, edit the copy
and load it. ``fr.load_style()`` needs the whole file, not only the changes:

.. code-block:: python

   fr.load_style("./my_style.yaml")
