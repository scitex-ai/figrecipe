Installation
============

Basic Installation
------------------

Use Python 3.10 or newer. Run the install command with the same Python
interpreter you will use for the examples.

.. code-block:: bash

    python -m pip install figrecipe

Full Installation
-----------------

Install with all optional dependencies:

.. code-block:: bash

    python -m pip install "figrecipe[all]"

This includes:

- ``editor``: GUI editor (Django + React)
- ``imaging``: Image processing (Pillow)
- ``mcp``: MCP server for AI integration (fastmcp)

Individual Extras
-----------------

Install specific extras:

.. code-block:: bash

    # GUI editor only
    python -m pip install "figrecipe[editor]"

    # MCP server only
    python -m pip install "figrecipe[mcp]"

    # Image processing only
    python -m pip install "figrecipe[imaging]"

Development Installation
------------------------

For development:

.. code-block:: bash

    git clone https://github.com/scitex-ai/figrecipe.git
    cd figrecipe
    python -m pip install -e ".[all,dev]"

Requirements
------------

Supported Python versions and dependency constraints are declared in the
`package metadata <https://github.com/scitex-ai/figrecipe/blob/main/pyproject.toml>`_.
The installer resolves required packages, including the shared SDK and SciPy,
automatically. Optional extras add requirements for their selected features.

On Python 3.10, a failed recipe save in a hosted project can leave its new
data directory behind. Automatic rollback of that directory requires
Python 3.11 or newer.
