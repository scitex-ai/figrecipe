"""Convert standalone diagrams to the figure recipe schema."""

from typing import Any, Dict


def convert_diagram_to_figure_recipe(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert standalone diagram YAML to figure recipe format.

    Standalone diagram recipes have ``type: diagram`` with the diagram
    specification under the ``diagram`` key.  This wraps them into the
    standard figure recipe structure so that the editor, composer, and
    reproducer can handle them uniformly.

    Parameters
    ----------
    data : dict
        Raw YAML data with ``type: diagram``.

    Returns
    -------
    dict
        Figure recipe data with embedded diagram call.
    """
    diagram_data = dict(data.get("diagram", {}))
    dpi = data.get("dpi", 200)

    # Compute figsize from diagram dimensions (mm -> inches)
    width_mm = diagram_data.get("width_mm", 200.0)
    height_mm = diagram_data.get("height_mm", 120.0)
    if "xlim" in diagram_data:
        xlim = diagram_data["xlim"]
        width_mm = (xlim[1] if isinstance(xlim, list) else xlim) - (
            xlim[0] if isinstance(xlim, list) else 0
        )
    if "ylim" in diagram_data:
        ylim = diagram_data["ylim"]
        height_mm = (ylim[1] if isinstance(ylim, list) else ylim) - (
            ylim[0] if isinstance(ylim, list) else 0
        )
    figsize = [width_mm / 25.4, height_mm / 25.4]
    diagram_kwargs = {"diagram_data": diagram_data}
    if data.get("font_config") is not None:
        diagram_kwargs["font_config"] = data["font_config"]

    return {
        "figrecipe": data.get("figrecipe", "1.0"),
        "id": data.get("id", "fig_diagram"),
        "created": data.get("created", ""),
        "matplotlib_version": "",
        "figure": {
            "figsize": figsize,
            "dpi": dpi,
            "rcparams": data.get("rcparams"),
        },
        "axes": {
            "ax_0_0": {
                "calls": [
                    {
                        "id": "diagram_0",
                        "function": "diagram",
                        "args": [],
                        "kwargs": diagram_kwargs,
                        "timestamp": data.get("created", ""),
                    }
                ],
                "decorations": [],
            }
        },
    }
