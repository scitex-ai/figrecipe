"""Encode figure records as recipe dictionaries."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ._core import FigureRecord


def figure_record_to_dict(record: "FigureRecord") -> dict:
    """Convert to dictionary for serialization."""
    result = {
        "figrecipe": "1.0",
        "id": record.id,
        "created": record.created,
        "matplotlib_version": record.matplotlib_version,
        "figure": {
            "figsize": list(record.figsize),
            "dpi": record.dpi,
        },
        "axes": {k: v.to_dict() for k, v in record.axes.items()},
    }
    # Persist grid shape (nrows, ncols) so panel-letter assignment is
    # deterministic when the recipe is re-loaded for reproduction.
    if record.nrows is not None and record.ncols is not None:
        result["figure"]["nrows"] = record.nrows
        result["figure"]["ncols"] = record.ncols
    # Add layout if set
    if record.layout is not None:
        result["figure"]["layout"] = record.layout
    # Add style if set
    if record.style is not None:
        result["figure"]["style"] = record.style
    # Add the full captured rcParams delta (primitives) if set
    if record.rcparams:
        result["figure"]["rcparams"] = record.rcparams
    # Add constrained_layout if True
    if record.constrained_layout:
        result["figure"]["constrained_layout"] = True
    if record.sharex is not False:
        result["figure"]["sharex"] = record.sharex
    if record.sharey is not False:
        result["figure"]["sharey"] = record.sharey
    # Persist the collapse flag only when True (keeps recipes lean); the
    # reproducer skips the constrained_layout panel pin for a collapsed save.
    if record.layout_collapsed:
        result["figure"]["layout_collapsed"] = True
    # Persist the clew-tracked flag only when True (keeps recipes lean).
    if record.clew_tracked:
        result["figure"]["clew_tracked"] = True
    # Add suptitle if set
    if record.suptitle is not None:
        result["figure"]["suptitle"] = record.suptitle
    # Add supxlabel if set
    if record.supxlabel is not None:
        result["figure"]["supxlabel"] = record.supxlabel
    # Add supylabel if set
    if record.supylabel is not None:
        result["figure"]["supylabel"] = record.supylabel
    # Add figure-level text annotations if any
    if record.figure_texts:
        result["figure"]["texts"] = record.figure_texts
    # Add panel_labels if set
    if record.panel_labels is not None:
        result["figure"]["panel_labels"] = record.panel_labels
    # Add metadata section for scientific figures
    metadata = {}
    if record.title_metadata is not None:
        metadata["title"] = record.title_metadata
    if record.caption is not None:
        metadata["caption"] = record.caption
    if record.stats is not None:
        metadata["stats"] = record.stats
    if record.sources:
        metadata["sources"] = record.sources
    if metadata:
        result["metadata"] = metadata
    if record.output_dpi is not None:
        result["figure"]["output_dpi"] = record.output_dpi
    if record.output_transparent is not None:
        result["figure"]["output_transparent"] = record.output_transparent
    if record.output_facecolor is not None:
        result["figure"]["output_facecolor"] = record.output_facecolor
    # Add crop_info if set (for bbox recalculation after cropping)
    if record.crop_info is not None:
        result["figure"]["crop_info"] = record.crop_info
    # Add tight-content layout if captured (for crop-aware composition)
    if record.content_bbox is not None:
        result["figure"]["content_bbox"] = record.content_bbox
    if record.panel_bbox is not None:
        result["figure"]["panel_bbox"] = record.panel_bbox
    if record.content_size_mm is not None:
        result["figure"]["content_size_mm"] = record.content_size_mm
    # Add mm_layout if set (for consistent cropping on reproduce)
    if record.mm_layout is not None:
        result["figure"]["mm_layout"] = record.mm_layout
    # Add colorbars if set
    if record.colorbars:
        result["figure"]["colorbars"] = record.colorbars
    # Add per-panel caption texts if set
    if record.figure_panel_captions is not None:
        result["figure"]["panel_captions"] = record.figure_panel_captions
    return result
