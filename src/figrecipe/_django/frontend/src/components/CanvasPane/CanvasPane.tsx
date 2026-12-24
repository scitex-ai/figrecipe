/** Center pane — Canvas with figure dropdown and toolbar.
 * Gallery categories moved to PlotTypeNav sidebar.
 */

import { useEffect, useState } from "react";
import { redo, undo } from "../../hooks/useUndoRedo";
import { useUndoRedoState } from "../../hooks/useUndoRedoState";
import { useEditorStore } from "../../store/useEditorStore";
import { canvasOf } from "../../types/editor";
import { Canvas } from "../Canvas/Canvas";
import { ExportDialog } from "../ExportDialog/ExportDialog";
import { ProjectRecipeList } from "../ProjectRecipes/ProjectRecipeList";
import { useSaveFlash } from "./useSaveFlash";
import { gettext, ngettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

export function CanvasPane({
  active = true,
  onRequestPanelTab,
  onRequestTablesTab,
}: {
  active?: boolean;
  /** Jump to the Panels row (empty canvas needs a way in). */
  onRequestPanelTab?: () => void;
  /** Jump to the Tables row (empty canvas needs its data source). */
  onRequestTablesTab?: () => void;
}) {
  const {
    placedFigures,
    selectedFigureId,
    save,
    restore,
    darkMode,
    setDarkMode,
    snapEnabled,
    showRulers,
    toggleSnap,
    toggleRulers,
    zoomControls,
    showHitmap,
    toggleHitmap,
  } = useEditorStore();
  const { canUndo, canRedo } = useUndoRedoState();
  const [exportOpen, setExportOpen] = useState(false);
  const [justSaved, saveWithFlash] = useSaveFlash(save);
  // Mount the drawing surface once, on its first visible visit. This leaves
  // session restoration ahead of its initial viewport read and keeps every
  // later tab switch from re-registering gesture listeners or resetting view.
  const [canvasMounted, setCanvasMounted] = useState(active);
  useEffect(() => {
    if (active) setCanvasMounted(true);
  }, [active]);

  // Figure label: selected figure name or count. When the canvas holds no
  // figures the label used to be the bare token "No figures" with no
  // explanation — say what it means and how to get out of it.
  const selectedFig = placedFigures.find((f) => f.id === selectedFigureId);
  // 1 Figure = 1 Canvas: this pane shows the selected figure's canvas
  // only. With no selection the fallback shows everything, so a stale
  // selection can never strand existing figures on a blank canvas.
  const activeCanvasKey = selectedFig ? canvasOf(selectedFig) : null;
  const canvasFigures = activeCanvasKey
    ? placedFigures.filter((f) => canvasOf(f) === activeCanvasKey)
    : placedFigures;
  const figLabel = selectedFig
    ? (selectedFig.path.split("/").pop() ?? gettext("figure"))
    : canvasFigures.length > 0
      ? interpolate(ngettext("%s figure", "%s figures", canvasFigures.length), [canvasFigures.length])
      : gettext("No figures yet");
  const figLabelTitle =
    canvasFigures.length === 0
      ? gettext("No figures are on the canvas yet. Add one from the plot-type gallery or open a recipe from the file tree.")
      : undefined;

  return (
    <>
      {/* Pane header with figure dropdown + toolbar actions */}
      <div className="pane-header">
        {/* Figure dropdown */}
        <div className="figure-dropdown-container">
          <button
            className="figure-dropdown-toggle"
            type="button"
            title={figLabelTitle}
          >
            <i className="fas fa-paint-brush" />
            <span className="figure-dropdown-label">{figLabel}</span>
            <i className="fas fa-chevron-down" />
          </button>
        </div>

        {/* Toolbar actions (right-aligned) — icon AND text, so no action
            is an icon-only mystery. Labels hide under narrow widths via
            CSS; titles and aria-labels carry the full description. */}
        <div className="pane-header-buttons pane-header-right">
          {/* Undo / Redo */}
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Undo (Ctrl+Z)")}
            aria-label={gettext("Undo (Ctrl+Z)")}
            disabled={!canUndo}
            onClick={undo}
          >
            <i className="fas fa-undo" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Undo")}</span>
          </button>
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Redo (Ctrl+Shift+Z)")}
            aria-label={gettext("Redo (Ctrl+Shift+Z)")}
            disabled={!canRedo}
            onClick={redo}
          >
            <i className="fas fa-redo" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Redo")}</span>
          </button>

          <span className="toolbar-sep" />

          {/* Snap / Rulers */}
          <button
            className={`pane-header-btn${snapEnabled ? " pane-header-btn--active" : ""}`}
            type="button"
            title={snapEnabled ? gettext("Snap: ON") : gettext("Snap: OFF")}
            aria-label={snapEnabled ? gettext("Snap: ON") : gettext("Snap: OFF")}
            onClick={toggleSnap}
          >
            <i className="fas fa-magnet" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Snap")}</span>
          </button>
          <button
            className={`pane-header-btn${showRulers ? " pane-header-btn--active" : ""}`}
            type="button"
            title={gettext("Toggle rulers")}
            aria-label={gettext("Toggle rulers")}
            onClick={toggleRulers}
          >
            <i className="fas fa-ruler-combined" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Rulers")}</span>
          </button>

          <span className="toolbar-sep" />

          {/* Zoom — dead until the Figure canvas mounts and registers its
              controls (operator batch apps-figrecipe-ui-feedback-20261023
              item 4): a click before that was a silent no-op. */}
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Zoom to fit")}
            aria-label={gettext("Zoom to fit")}
            disabled={canvasFigures.length === 0 || !zoomControls}
            onClick={zoomControls?.zoomToFit}
          >
            <i className="fas fa-compress-arrows-alt" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Fit")}</span>
          </button>

          {/* Hitmap — also the entry point for selecting a plot element */}
          <button
            className={`pane-header-btn${showHitmap ? " pane-header-btn--active" : ""}`}
            type="button"
            title={gettext("Toggle hit regions — click a plot element to select it")}
            aria-label={gettext("Toggle hit regions — click a plot element to select it")}
            disabled={canvasFigures.length === 0}
            onClick={toggleHitmap}
          >
            <i className="fas fa-bullseye" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Regions")}</span>
          </button>

          <span className="toolbar-sep" />

          {/* Save / Restore / Export */}
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Save (Ctrl+S)")}
            aria-label={gettext("Save (Ctrl+S)")}
            disabled={canvasFigures.length === 0}
            onClick={() => void saveWithFlash()}
          >
            <i className={justSaved ? "fas fa-check" : "fas fa-save"} aria-hidden="true" />
            <span className="pane-header-btn__label" aria-live="polite">
              {justSaved ? gettext("Saved") : gettext("Save")}
            </span>
          </button>
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Discard the changes of the look since the recipe was made")}
            aria-label={gettext("Discard the changes of the look since the recipe was made")}
            disabled={canvasFigures.length === 0}
            onClick={restore}
          >
            <i className="fas fa-undo-alt" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Reset look")}</span>
          </button>
          <button
            className="pane-header-btn"
            type="button"
            title={gettext("Export (PNG/SVG/PDF)")}
            aria-label={gettext("Export (PNG/SVG/PDF)")}
            disabled={canvasFigures.length === 0}
            onClick={() => setExportOpen(true)}
          >
            <i className="fas fa-download" aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Export")}</span>
          </button>

          <span className="toolbar-sep" />

          {/* Theme toggle */}
          <button
            className="pane-header-btn"
            type="button"
            title={darkMode ? gettext("Switch to light mode") : gettext("Switch to dark mode")}
            aria-label={darkMode ? gettext("Switch to light mode") : gettext("Switch to dark mode")}
            onClick={() => setDarkMode(!darkMode)}
          >
            <i className={darkMode ? "fas fa-moon" : "fas fa-circle-half-stroke"} aria-hidden="true" />
            <span className="pane-header-btn__label">{gettext("Theme")}</span>
          </button>
        </div>
      </div>

      {/* Canvas content */}
      <div className="pane-content canvas-content">
        {canvasFigures.length === 0 ? (
          <div className="canvas-empty" role="note">
            <p className="canvas-empty__title">{gettext("No figures yet")}</p>
            <ProjectRecipeList variant="block" />
            <p className="canvas-empty__model">
              {gettext("A figure depends on its panels — open Panels to draw one, or pick CSVs in Data.")}
            </p>
            <div className="gallery-start-actions">
              <button
                type="button"
                className="gallery-start-primary"
                onClick={onRequestPanelTab}
              >
                <i className="fas fa-chart-line" aria-hidden="true" />
                {gettext("Open Panels")}
              </button>
              <button
                type="button"
                className="gallery-start-primary"
                onClick={onRequestTablesTab}
              >
                <i className="fas fa-table" aria-hidden="true" />
                {gettext("Go to Data")}
              </button>
            </div>
          </div>
        ) : (
          canvasMounted && <Canvas active={active} />
        )}
      </div>

      {/* Export dialog */}
      {exportOpen && <ExportDialog onClose={() => setExportOpen(false)} />}
    </>
  );
}
