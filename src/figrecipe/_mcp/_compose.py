"""Compose panels and return a layout that the MCP tool can reuse."""

from typing import Any, Dict, List, Optional, Tuple, Union

PanelSources = Union[List[str], Dict[str, Dict[str, Union[List[float], str]]]]


def compose_panels(
    sources: PanelSources,
    output_path: str,
    *,
    layout: str,
    gap_mm: float,
    dpi: int,
    panel_labels: bool,
    label_style: str,
    caption: Optional[str],
    canvas_size_mm: Optional[Tuple[float, float]],
) -> Dict[str, Any]:
    """Render and save the figure, preserving the positions and source paths."""
    from pathlib import Path

    import matplotlib.pyplot as plt

    from .. import compose as fr_compose
    from .. import save as fr_save
    from .._api._plot import add_source_line_below
    from .._api._sources import sources_of_panels
    from .._composition._layout_solver import solve_layout_to_mm

    # Convert list sources to mm-based dict
    if isinstance(sources, list):
        sources_mm = solve_layout_to_mm(sources, layout, gap_mm)
    else:
        sources_mm = {
            p: {
                "xy_mm": tuple(s["xy_mm"]),
                "size_mm": tuple(s["size_mm"]),
                **({"source": s["source"]} if "source" in s else {}),
            }
            for p, s in sources.items()
        }

    # Create composed figure using unified matplotlib-based API
    fig, _ = fr_compose(
        sources=sources_mm,
        canvas_size_mm=tuple(canvas_size_mm) if canvas_size_mm else None,
        dpi=dpi,
        panel_labels=panel_labels,
        label_style=label_style,
        caption=caption,
    )
    panel_sources = sources_of_panels(sources_mm)
    add_source_line_below(fig, panel_sources)

    # Save output with recipe
    output_path = Path(output_path)
    fr_save(fig, output_path, verbose=False, validate=False)

    result = {
        "output_path": str(output_path),
        "success": True,
        "sources": panel_sources.report,
        "layout_spec": {
            "canvas_size_mm": list(fig.record.canvas_size_mm)
            if hasattr(fig.record, "canvas_size_mm")
            else None,
            "panels": {
                p: {
                    "xy_mm": list(s["xy_mm"]),
                    "size_mm": list(s["size_mm"]),
                    **({"source": s["source"]} if "source" in s else {}),
                }
                for p, s in sources_mm.items()
            },
        },
        "recipe_path": str(output_path.with_suffix(".yaml")),
    }

    plt.close(fig._fig if hasattr(fig, "_fig") else fig)
    return result
