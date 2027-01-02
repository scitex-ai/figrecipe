Plot Gallery
============

The Python examples demonstrate the plots shown. The YAML examples use
their own data. Save the first YAML block as ``spec.yaml`` and run
``figrecipe plot spec.yaml -o figure.png``. The MCP server accepts the same
declarative format.

Basic Plots
-----------

Line Plot
^^^^^^^^^

.. figure:: /_static/gallery_line.png
   :alt: Line Plot
   :width: 80%
   :align: center

   Line plot with multiple series.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots(constrained_layout=False)
   x = np.linspace(0, 10, 100)
   ax.plot(x, np.sin(x), label="sin(x)", id="sine")
   ax.plot(x, np.cos(x), label="cos(x)", id="cosine")
   ax.set_xlabel("X")
   ax.set_ylabel("Y")
   ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=2)
   fr.save(fig, "line_plot.png")

MCP Specification:

.. code-block:: yaml

   figure:
     width_mm: 80
     height_mm: 50
   plots:
     - type: line
       x: [0, 1, 2, 3, 4, 5]
       y: [0, 1, 4, 9, 16, 25]
       label: "quadratic"
   xlabel: "X"
   ylabel: "Y"
   title: "Line Plot"

Scatter Plot
^^^^^^^^^^^^

.. figure:: /_static/gallery_scatter.png
   :alt: Scatter Plot
   :width: 80%
   :align: center

   Scatter plot colored by the horizontal coordinate.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   np.random.seed(42)
   x = np.random.randn(50)
   y = x + np.random.randn(50) * 0.5
   ax.scatter(x, y, c=x, cmap="viridis", s=18, alpha=0.75, id="data")
   ax.set_xlabel("X")
   ax.set_ylabel("Y")
   fr.save(fig, "scatter_plot.png")

MCP Specification:

.. code-block:: yaml

   plots:
     - type: scatter
       x: [1, 2, 3, 4, 5]
       y: [2, 4, 1, 5, 3]
       c: [0.1, 0.3, 0.5, 0.7, 0.9]
       cmap: viridis
       s: 50
   xlabel: "X"
   ylabel: "Y"

Bar Plot
^^^^^^^^

.. figure:: /_static/gallery_bar.png
   :alt: Bar Plot
   :width: 80%
   :align: center

   Vertical bar plot.

.. code-block:: python

   import figrecipe as fr

   fig, ax = fr.subplots()
   categories = ["A", "B", "C", "D", "E"]
   values = [23, 45, 12, 67, 34]
   ax.bar(categories, values, color="blue", id="bars")
   ax.set_xlabel("Category")
   ax.set_ylabel("Value")
   fr.save(fig, "bar_plot.png")

MCP Specification:

.. code-block:: yaml

   plots:
     - type: bar
       x: ["A", "B", "C", "D"]
       height: [10, 20, 15, 25]
       color: blue
   xlabel: "Category"
   ylabel: "Value"

Statistical Plots
-----------------

Histogram
^^^^^^^^^

.. figure:: /_static/gallery_hist.png
   :alt: Histogram
   :width: 80%
   :align: center

   Histogram showing data distribution.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   np.random.seed(42)
   data = np.random.randn(1000)
   ax.hist(data, bins=30, alpha=0.7, color="blue", edgecolor="white", id="hist")
   ax.set_xlabel("Value")
   ax.set_ylabel("Frequency")
   fr.save(fig, "histogram.png")

Box Plot
^^^^^^^^

.. figure:: /_static/gallery_boxplot.png
   :alt: Box Plot
   :width: 80%
   :align: center

   Box plot comparing distributions.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   np.random.seed(42)
   data = [np.random.randn(100) + i for i in range(4)]
   ax.boxplot(data, id="boxplot")
   ax.set_xticks([1, 2, 3, 4], labels=["A", "B", "C", "D"])
   ax.set_xlabel("Group")
   ax.set_ylabel("Value")
   fr.save(fig, "boxplot.png")

Violin Plot
^^^^^^^^^^^

.. figure:: /_static/gallery_violin.png
   :alt: Violin Plot
   :width: 80%
   :align: center

   Violin plot showing distribution shape.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   np.random.seed(42)
   data = [np.random.randn(100) + i for i in range(4)]
   ax.violinplot(data, positions=[1, 2, 3, 4], id="violin")
   ax.set_xticks([1, 2, 3, 4])
   ax.set_xticklabels(["A", "B", "C", "D"])
   fr.save(fig, "violinplot.png")

2D Plots
--------

Heatmap / Imshow
^^^^^^^^^^^^^^^^

.. figure:: /_static/gallery_heatmap.png
   :alt: Heatmap
   :width: 80%
   :align: center

   Heatmap visualization of 2D data.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   np.random.seed(42)
   data = np.random.randn(10, 10)
   im = ax.imshow(data, cmap="coolwarm", id="heatmap")
   fig.colorbar(im, ax=ax, label="Value (a.u.)")
   fr.save(fig, "heatmap.png")

Contour Plot
^^^^^^^^^^^^

.. figure:: /_static/gallery_contour.png
   :alt: Contour Plot
   :width: 80%
   :align: center

   Filled contour plot.

.. code-block:: python

   import figrecipe as fr
   import numpy as np

   fig, ax = fr.subplots()
   x = np.linspace(-3, 3, 100)
   y = np.linspace(-3, 3, 100)
   X, Y = np.meshgrid(x, y)
   Z = np.sin(X) * np.cos(Y)
   cs = ax.contourf(X, Y, Z, levels=20, cmap="viridis", id="contour")
   ax.set_xlabel("X")
   ax.set_ylabel("Y")
   fig.colorbar(cs, ax=ax, label="Field value (a.u.)")
   fr.save(fig, "contour.png")

Common Plot Methods
-------------------

**Line & Curve:**
``plot``, ``step``, ``fill``, ``fill_between``, ``fill_betweenx``, ``errorbar``, ``stackplot``, ``stairs``

**Scatter & Points:**
``scatter``

**Bar & Categorical:**
``bar``, ``barh``

**Distribution:**
``hist``, ``hist2d``, ``boxplot``, ``violinplot``, ``ecdf``

**2D Image & Matrix:**
``imshow``, ``matshow``, ``pcolor``, ``pcolormesh``, ``hexbin``, ``spy``

**Contour & Surface:**
``contour``, ``contourf``, ``tricontour``, ``tricontourf``, ``tripcolor``, ``triplot``

**Spectral & Signal:**
``specgram``, ``psd``, ``csd``, ``cohere``, ``angle_spectrum``, ``magnitude_spectrum``, ``phase_spectrum``, ``acorr``, ``xcorr``

**Vector & Flow:**
``quiver``, ``barbs``, ``streamplot``

**Special:**
``pie``, ``stem``, ``eventplot``, ``loglog``, ``semilogx``, ``semilogy``, ``graph``

CSV Column Workflow
-------------------

Save this input as ``experiment_data.csv`` beside ``spec.yaml``.

.. code-block:: text

   time_seconds,signal_amplitude
   0,1
   1,3
   2,5
   3,4

Use the column names as the ``x`` and ``y`` values. Run the plot command
from the directory containing both files.

.. code-block:: yaml

   plots:
     - type: scatter
       data_file: "experiment_data.csv"
       x: "time_seconds"
       y: "signal_amplitude"
       label: "Experiment 1"

   xlabel: "Time (s)"
   ylabel: "Amplitude"

Statistical Annotations
-----------------------

Place a bracket at the x positions of the two groups. The p-value below
illustrates the display format. Use the result of your analysis for real data.

.. code-block:: yaml

   plots:
     - type: bar
       x: ["A", "B"]
       height: [0.7, 0.95]
   ylabel: "Value (a.u.)"
   ylim: [0, 1.4]
   stat_annotations:
     - x1: 0
       x2: 1
       y: 1.15
       p_value: 0.003
       style: p_value
