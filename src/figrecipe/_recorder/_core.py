#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Timestamp: "2025-12-23 09:57:28 (ywatanabe)"
# File: /home/ywatanabe/proj/figrecipe/src/figrecipe/_recorder.py


"""Core recording functionality for figrecipe."""

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import matplotlib

from .._utils._grid import grid_id, parse_grid_id
from .._utils._reproducible import now_isoformat


class _AutoFigureId(str):
    """Marks an id figrecipe generated (vs one the user or a recipe gave)."""


def _new_figure_id() -> str:
    return _AutoFigureId(f"fig_{uuid.uuid4().hex[:8]}")


@dataclass
class CallRecord:
    """Record of a single plotting call."""

    id: str
    function: str
    args: List[Dict[str, Any]]
    kwargs: Dict[str, Any]
    timestamp: str = field(default_factory=now_isoformat)
    ax_position: Tuple[int, int] = (0, 0)
    # Statistics associated with this plot call (e.g., n, mean, sem)
    stats: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization.

        ``args``/``kwargs`` are SHALLOW-COPIED so the save pipeline
        (``_process_arrays_for_save`` pops ``_array`` and rewrites ``data``
        in place) mutates only this snapshot, never the live record. Without
        the copy, serializing a record DESTROYS its in-memory ``_array``: a
        second save/compose of the same live record then emits a data
        reference with no CSV written behind it, so reproduce raises
        ``FileNotFoundError: <name>_data/<id>_x.csv`` (the flaky imshow
        nested/compose-of-composed round-trip failure). The ``_array`` values
        are shared by reference (not deep-copied) -- the save path only reads
        them, and deep-copying the arrays would defeat file-based storage.
        """
        result = {
            "id": self.id,
            "function": self.function,
            "args": [dict(a) if isinstance(a, dict) else a for a in self.args],
            "kwargs": dict(self.kwargs),
            "timestamp": self.timestamp,
        }
        if self.stats is not None:
            result["stats"] = self.stats
        return result

    @classmethod
    def from_dict(
        cls, data: Dict[str, Any], ax_position: Tuple[int, int] = (0, 0)
    ) -> "CallRecord":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            function=data["function"],
            args=data["args"],
            kwargs=data["kwargs"],
            timestamp=data.get("timestamp", ""),
            ax_position=ax_position,
            stats=data.get("stats"),
        )


@dataclass
class AxesRecord:
    """Record of all calls on a single axes."""

    position: Tuple[int, int]
    calls: List[CallRecord] = field(default_factory=list)
    decorations: List[CallRecord] = field(default_factory=list)
    # Panel-level caption (e.g., "(A) Description of this panel")
    caption: Optional[str] = None
    # Panel-level statistics (e.g., summary stats, comparison results)
    stats: Optional[Dict[str, Any]] = None
    # Panel visibility (for composition)
    visible: bool = True
    # Axes bbox [left, bottom, width, height] in the *cropped* image fraction
    # (see _capture_axes_bboxes) -- used for alignment/snap.
    bbox: Optional[List[float]] = None
    # The FINAL rendered view limits (ax.get_xlim()/get_ylim()) captured from
    # the live figure at SAVE time (see _capture_axes_bboxes), AFTER every call,
    # decoration and tick finalizer has run. The reproducer re-applies THESE as
    # the authoritative last word so the recorded view wins over autoscale
    # (NeuroVista Ask 2) WITHOUT clobbering a legitimate later change -- e.g.
    # rotate_labels re-runs the locator and snaps set_ylim(0, 24) out to
    # (0, 25); the set_ylim *args* alone would wrongly revert that on replay.
    # ``None`` on legacy recipes -> reproducer falls back to the set_*lim args.
    final_xlim: Optional[Tuple[float, float]] = None
    final_ylim: Optional[Tuple[float, float]] = None
    # The FINAL rendered spine visibility per side ({"top","right","left",
    # "bottom"} -> bool), captured from the live axes at SAVE time (see
    # _capture_axes_bboxes) AFTER every call/decoration/style pass has run.
    # The reproducer re-applies it LAST so whatever the user did to the spines
    # -- raw ``ax.spines[s].set_visible(...)``, ``ax.hide_spines()`` or a style
    # behaviour -- is reproduced faithfully. Without it, a script that hides ALL
    # spines (NeuroVista Fig03b grid) loses left+bottom on replay because the
    # style only hides top+right, leaving a spurious L-shaped spine (MSE 117).
    # ``None`` on legacy recipes -> reproducer leaves the style default alone.
    final_spines: Optional[Dict[str, bool]] = None
    # Same, but in the *uncropped* figure fraction (mpl ax.get_position()).
    # Paired with FigureRecord.content_bbox it lets compose tile crop-aware.
    bbox_uncropped: Optional[List[float]] = None
    # Colorbars that a call of this axes drew itself (``stx_conf_mat``,
    # ``sns.heatmap``), same frame: no record of their own says where the
    # layout engine put them.
    colorbar_bboxes: Optional[List[List[float]]] = None
    # The exact ``add_axes([l, b, w, h])`` input ``plt.compose`` used to place
    # this panel (uncropped figure fraction, PRE-replay). Unlike ``bbox`` (the
    # POST-replay, cropped position) this lets the reproducer rebuild the panel
    # by the SAME construction compose used -- ``add_axes(compose_bbox)`` then
    # replay -- so divider plotters (stx_scatter_hist) re-split identically and
    # every panel lands pixel-for-pixel where the live compose put it.
    compose_bbox: Optional[List[float]] = None
    # Axes of the same source panel this one shares a scale with in a composed
    # figure, e.g. {"y": "ax_mm_0"} (None: no shared scale).
    compose_share: Optional[Dict[str, str]] = None
    # Managed inset sub-panels (ax.inset_axes). On a recipe LOADED from disk this
    # holds the deserialized list of {bounds, transform, axes_record}; during LIVE
    # recording it stays None and `subpanel_recorders` (below) is used instead.
    subpanels: Optional[List[Dict[str, Any]]] = None
    # Transient: live child Recorders for inset axes, populated while recording.
    # NOT serialized directly — to_dict() converts them into `subpanels`.
    subpanel_recorders: List[Any] = field(
        default_factory=list, repr=False, compare=False
    )

    def add_call(self, record: CallRecord) -> None:
        """Add a plotting call record."""
        self.calls.append(record)

    def add_decoration(self, record: CallRecord) -> None:
        """Add a decoration call (set_xlabel, etc.)."""
        self.decorations.append(record)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "calls": [c.to_dict() for c in self.calls],
            "decorations": [d.to_dict() for d in self.decorations],
        }
        if self.bbox is not None:
            result["bbox"] = self.bbox
        if self.final_xlim is not None:
            result["final_xlim"] = list(self.final_xlim)
        if self.final_ylim is not None:
            result["final_ylim"] = list(self.final_ylim)
        if self.final_spines is not None:
            result["final_spines"] = dict(self.final_spines)
        if self.bbox_uncropped is not None:
            result["bbox_uncropped"] = self.bbox_uncropped
        if self.colorbar_bboxes:
            result["colorbar_bboxes"] = self.colorbar_bboxes
        if self.compose_bbox is not None:
            result["compose_bbox"] = self.compose_bbox
        if self.compose_share:
            result["compose_share"] = self.compose_share
        if self.caption is not None:
            result["caption"] = self.caption
        if self.stats is not None:
            result["stats"] = self.stats
        if not self.visible:  # Only serialize if hidden (default is True)
            result["visible"] = False

        # Serialize managed inset sub-panels. Live recording stores child
        # Recorders in `subpanel_recorders`; a loaded recipe stores rebuilt
        # AxesRecords in `subpanels` (re-save path). Each child has exactly one
        # axes, fetched key-agnostically (its key is grid_id(0,0), not literal).
        subpanels_out = []
        for entry in self.subpanel_recorders:
            child_axes = entry["recorder"].figure_record.axes
            child_ax_rec = next(iter(child_axes.values()), None)
            if child_ax_rec is not None:
                subpanels_out.append(
                    {
                        "bounds": entry["bounds"],
                        "transform": entry["transform"],
                        "axes": child_ax_rec.to_dict(),
                    }
                )
        if not subpanels_out and self.subpanels:
            for sp in self.subpanels:
                rec = sp.get("axes_record")
                if rec is not None:
                    subpanels_out.append(
                        {
                            "bounds": sp["bounds"],
                            "transform": sp.get("transform", "axes"),
                            "axes": rec.to_dict(),
                        }
                    )
        if subpanels_out:
            result["subpanels"] = subpanels_out
        return result


def _axes_record_from_dict(
    ax_data: Dict[str, Any], position: Tuple[int, int]
) -> "AxesRecord":
    """Rebuild an AxesRecord from a serialized dict (recursive for inset sub-panels)."""
    final_xlim = ax_data.get("final_xlim")
    final_ylim = ax_data.get("final_ylim")
    ax_record = AxesRecord(
        position=position,
        caption=ax_data.get("caption"),
        stats=ax_data.get("stats"),
        visible=ax_data.get("visible", True),
        bbox=ax_data.get("bbox"),
        final_xlim=tuple(final_xlim) if final_xlim is not None else None,
        final_ylim=tuple(final_ylim) if final_ylim is not None else None,
        final_spines=ax_data.get("final_spines"),
        bbox_uncropped=ax_data.get("bbox_uncropped"),
        colorbar_bboxes=ax_data.get("colorbar_bboxes"),
        compose_bbox=ax_data.get("compose_bbox"),
        compose_share=ax_data.get("compose_share"),
    )
    for call_data in ax_data.get("calls", []):
        ax_record.calls.append(CallRecord.from_dict(call_data, position))
    for dec_data in ax_data.get("decorations", []):
        ax_record.decorations.append(CallRecord.from_dict(dec_data, position))
    raw_subpanels = ax_data.get("subpanels")
    if raw_subpanels:
        loaded = []
        for sp in raw_subpanels:
            child = _axes_record_from_dict(sp.get("axes", {}), (0, 0))
            loaded.append(
                {
                    "bounds": sp["bounds"],
                    "transform": sp.get("transform", "axes"),
                    "axes_record": child,
                }
            )
        ax_record.subpanels = loaded
    return ax_record


@dataclass
class FigureRecord:
    """Record of an entire figure."""

    # Auto-generated ids are random; under SOURCE_DATE_EPOCH, save_recipe
    # replaces an auto id (never a given one) with a content hash.
    id: str = field(default_factory=_new_figure_id)
    created: str = field(default_factory=now_isoformat)
    matplotlib_version: str = field(default_factory=lambda: matplotlib.__version__)
    figsize: Tuple[float, float] = (6.4, 4.8)
    dpi: int = 300
    # Grid shape of the figure (nrows, ncols). Stored so the recipe / data-file
    # naming layer can compute deterministic, row-major panel labels (A, B, C,
    # …) from a panel's (row, col) position. ``None`` on legacy recipes loaded
    # from disk that pre-date this field — the consumer must treat that as
    # "single panel, no panel suffix".
    nrows: Optional[int] = None
    ncols: Optional[int] = None
    axes: Dict[str, AxesRecord] = field(default_factory=dict)
    # Layout parameters (subplots_adjust)
    layout: Optional[Dict[str, float]] = None
    # Style parameters
    style: Optional[Dict[str, Any]] = None
    # Full active rcParams captured as primitives -- the delta from
    # matplotlib.rcParamsDefault at figure-build time. Restored via rc_context
    # on replay so a recipe reproduces pixel-identically even when the render
    # depended on a loaded theme (SCITEX_STYLE) or a globally-set rcParam that
    # is NOT in figrecipe's curated ``style`` block. ``None`` on legacy recipes.
    rcparams: Optional[Dict[str, Any]] = None
    # Constrained layout flag
    constrained_layout: bool = False
    # True when constrained_layout COLLAPSED at save time (axes shrank to zero,
    # e.g. a tiny mm figure with large decorations). The save then abandons the
    # deterministic content-bbox crop for the content-aware re-measure fallback
    # (``_collapse_detected`` in ``save_figure``), so the reproducer must NOT pin
    # the panels to their degenerate recorded geometry -- it must re-measure the
    # same un-pinned ink. Captured at SAVE; ``False`` on legacy recipes (which
    # then take the pin path, matching their pre-flag behaviour).
    layout_collapsed: bool = False
    # True when the recipe was written while a scitex-clew session was
    # active. Best-effort provenance observability: the editor reads it back
    # as the tracked indicator. Untracked saves leave it False (and the key
    # out of the YAML, keeping recipes lean).
    clew_tracked: bool = False
    # Figure-level decorations (suptitle, supxlabel, supylabel)
    suptitle: Optional[Dict[str, Any]] = None
    supxlabel: Optional[Dict[str, Any]] = None
    supylabel: Optional[Dict[str, Any]] = None
    # Arbitrary figure-level text annotations (fig.text() calls) —
    # each entry is {"x", "y", "s", "kwargs"}.
    figure_texts: List[Dict[str, Any]] = field(default_factory=list)
    # Panel labels (A, B, C, D for multi-panel figures)
    panel_labels: Optional[Dict[str, Any]] = None
    # Metadata for scientific figures (not rendered, stored in recipe)
    title_metadata: Optional[str] = None  # Figure title for publication/reference
    caption: Optional[str] = None  # Figure caption (e.g., "Fig. 1. Description...")
    # Figure-level statistics (e.g., comparisons across panels, summary)
    stats: Optional[Dict[str, Any]] = None
    # Crop information for post-save cropping (enables correct bbox recalculation)
    crop_info: Optional[Dict[str, Any]] = None
    # Tight content bbox [l, b, w, h] in *uncropped* figure fraction (from
    # get_tightbbox): real ink extent; may exceed [0,1]. Crop-aware compose.
    content_bbox: Optional[List[float]] = None
    # The same box without the notes below the figure (caption, source line):
    # what a composed figure places, as it writes one caption and one source line
    # for all panels. Only recorded when there are such notes.
    # Tight content size [w_mm, h_mm] of what compose places. dpi-independent.
    content_size_mm: Optional[List[float]] = None
    # mm_layout for auto-cropping during save (enables consistent cropping on reproduce)
    mm_layout: Optional[Dict[str, Any]] = None
    # Source data directories for composition (enables symlinks instead of copying)
    # Maps ax_key -> source data directory path
    source_data_dirs: Optional[Dict[str, Path]] = None
    # Colorbar calls: list of {ax_key, ax_keys, kwargs, cax_bbox}. ``ax_key`` is
    # the first source axes (used to locate the mappable on replay); ``ax_keys``
    # lists ALL axes the colorbar stole space from (``fig.colorbar(im, ax=[...])``);
    # ``cax_bbox`` is the colorbar Axes' resolved [l, b, w, h] figure-fraction
    # position, captured at SAVE time after the layout settled so replay can pin
    # the colorbar geometry exactly instead of re-stealing space (the re-steal is
    # NOT reproducible under constrained_layout -- draw-history-dependent).
    colorbars: List[Dict[str, Any]] = field(default_factory=list)
    # Transient: live matplotlib ``Colorbar`` objects, index-aligned with
    # ``colorbars``, populated while recording. NOT serialized; the save path
    # reads each colorbar's resolved cax position into ``cax_bbox``.
    live_colorbars: List[Any] = field(default_factory=list, repr=False, compare=False)
    # Per-panel caption texts (set via fr.compose(panel_captions=...))
    figure_panel_captions: Optional[List[str]] = None
    # Subplot construction semantics; absent on legacy recipes means unshared.
    # Append fields to retain the positional constructor order of older callers.
    sharex: Union[bool, str] = False
    sharey: Union[bool, str] = False
    # See ``content_bbox``: the box compose places when notes stand below.
    panel_bbox: Optional[List[float]] = None
    # Project files behind the figure whose recorded origin stands under it:
    # {"file", "text"} each. The drawn line itself is one of ``figure_texts``.
    sources: Optional[List[Dict[str, Any]]] = None
    # The id figrecipe generated for this record, if it did (else None).
    auto_id: Optional[str] = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if isinstance(self.id, _AutoFigureId):
            self.id = str(self.id)
            self.auto_id = self.id

    @property
    def id_is_auto(self) -> bool:
        """True while ``id`` is still the one figrecipe generated."""
        return self.auto_id is not None and self.id == self.auto_id

    def get_axes_key(self, row: int, col: int) -> str:
        """Get dictionary key for axes at position."""
        return grid_id(row, col)

    def get_or_create_axes(self, row: int, col: int) -> AxesRecord:
        """Get or create axes record at position."""
        key = self.get_axes_key(row, col)
        if key not in self.axes:
            self.axes[key] = AxesRecord(position=(row, col))
        return self.axes[key]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "figrecipe": "1.0",
            "id": self.id,
            "created": self.created,
            "matplotlib_version": self.matplotlib_version,
            "figure": {
                "figsize": list(self.figsize),
                "dpi": self.dpi,
            },
            "axes": {k: v.to_dict() for k, v in self.axes.items()},
        }
        # Persist grid shape (nrows, ncols) so panel-letter assignment is
        # deterministic when the recipe is re-loaded for reproduction.
        if self.nrows is not None and self.ncols is not None:
            result["figure"]["nrows"] = self.nrows
            result["figure"]["ncols"] = self.ncols
        # Add layout if set
        if self.layout is not None:
            result["figure"]["layout"] = self.layout
        # Add style if set
        if self.style is not None:
            result["figure"]["style"] = self.style
        # Add the full captured rcParams delta (primitives) if set
        if self.rcparams:
            result["figure"]["rcparams"] = self.rcparams
        # Add constrained_layout if True
        if self.constrained_layout:
            result["figure"]["constrained_layout"] = True
        if self.sharex is not False:
            result["figure"]["sharex"] = self.sharex
        if self.sharey is not False:
            result["figure"]["sharey"] = self.sharey
        # Persist the collapse flag only when True (keeps recipes lean); the
        # reproducer skips the constrained_layout panel pin for a collapsed save.
        if self.layout_collapsed:
            result["figure"]["layout_collapsed"] = True
        # Persist the clew-tracked flag only when True (keeps recipes lean).
        if self.clew_tracked:
            result["figure"]["clew_tracked"] = True
        # Add suptitle if set
        if self.suptitle is not None:
            result["figure"]["suptitle"] = self.suptitle
        # Add supxlabel if set
        if self.supxlabel is not None:
            result["figure"]["supxlabel"] = self.supxlabel
        # Add supylabel if set
        if self.supylabel is not None:
            result["figure"]["supylabel"] = self.supylabel
        # Add figure-level text annotations if any
        if self.figure_texts:
            result["figure"]["texts"] = self.figure_texts
        # Add panel_labels if set
        if self.panel_labels is not None:
            result["figure"]["panel_labels"] = self.panel_labels
        # Add metadata section for scientific figures
        metadata = {}
        if self.title_metadata is not None:
            metadata["title"] = self.title_metadata
        if self.caption is not None:
            metadata["caption"] = self.caption
        if self.stats is not None:
            metadata["stats"] = self.stats
        if self.sources:
            metadata["sources"] = self.sources
        if metadata:
            result["metadata"] = metadata
        # Add crop_info if set (for bbox recalculation after cropping)
        if self.crop_info is not None:
            result["figure"]["crop_info"] = self.crop_info
        # Add tight-content layout if captured (for crop-aware composition)
        if self.content_bbox is not None:
            result["figure"]["content_bbox"] = self.content_bbox
        if self.panel_bbox is not None:
            result["figure"]["panel_bbox"] = self.panel_bbox
        if self.content_size_mm is not None:
            result["figure"]["content_size_mm"] = self.content_size_mm
        # Add mm_layout if set (for consistent cropping on reproduce)
        if self.mm_layout is not None:
            result["figure"]["mm_layout"] = self.mm_layout
        # Add colorbars if set
        if self.colorbars:
            result["figure"]["colorbars"] = self.colorbars
        # Add per-panel caption texts if set
        if self.figure_panel_captions is not None:
            result["figure"]["panel_captions"] = self.figure_panel_captions
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FigureRecord":
        """Create from dictionary."""
        fig_data = data.get("figure", {})
        metadata = data.get("metadata", {})
        record = cls(
            id=data["id"] if "id" in data else _new_figure_id(),
            created=data.get("created", ""),
            matplotlib_version=data.get("matplotlib_version", ""),
            figsize=tuple(fig_data.get("figsize", [6.4, 4.8])),
            dpi=fig_data.get("dpi", 300),
            nrows=fig_data.get("nrows"),
            ncols=fig_data.get("ncols"),
            layout=fig_data.get("layout"),
            style=fig_data.get("style"),
            rcparams=fig_data.get("rcparams"),
            constrained_layout=fig_data.get("constrained_layout", False),
            sharex=fig_data.get("sharex", False),
            sharey=fig_data.get("sharey", False),
            layout_collapsed=fig_data.get("layout_collapsed", False),
            clew_tracked=fig_data.get("clew_tracked", False),
            suptitle=fig_data.get("suptitle"),
            supxlabel=fig_data.get("supxlabel"),
            supylabel=fig_data.get("supylabel"),
            figure_texts=list(fig_data.get("texts", [])),
            panel_labels=fig_data.get("panel_labels"),
            title_metadata=metadata.get("title"),
            caption=metadata.get("caption"),
            stats=metadata.get("stats"),
            crop_info=fig_data.get("crop_info"),
            content_bbox=fig_data.get("content_bbox"),
            content_size_mm=fig_data.get("content_size_mm"),
            mm_layout=fig_data.get("mm_layout"),
            colorbars=fig_data.get("colorbars", []),
            figure_panel_captions=fig_data.get("panel_captions"),
            panel_bbox=fig_data.get("panel_bbox"),
            sources=metadata.get("sources"),
        )

        # Reconstruct axes
        for ax_key, ax_data in data.get("axes", {}).items():
            # Parse position from key (accepts "r0c1" or legacy "ax_0_1")
            parsed = parse_grid_id(ax_key)
            row, col = parsed if parsed else (0, 0)

            ax_record = _axes_record_from_dict(ax_data, (row, col))

            # Re-key grid axes to the canonical "r{row}c{col}" id (so legacy
            # "ax_{row}_{col}" recipes normalize), BUT preserve non-grid keys
            # verbatim -- mm-composed figures key panels "ax_mm_0", "ax_mm_1", …
            # which don't parse as a grid; re-keying them all to grid_id(0,0)
            # collapsed every panel into one, so a composed figure reproduced as
            # a single panel at the wrong size.
            key = grid_id(row, col) if parsed is not None else ax_key
            record.axes[key] = ax_record

        return record


# EOF
