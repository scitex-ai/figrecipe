/**
 * Main canvas — vis_app architecture.
 *
 * Outer container captures zoom/pan events.
 * Inner .vis-rulers-area (3x3 grid) gets CSS transform.
 * Rulers and canvas move as one object.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useContextMenu } from "../../hooks/useContextMenu";
import { useScopedZoom } from "../../hooks/useScopedZoom";
import { CANVAS_H, CANVAS_W, DPI } from "../../hooks/useSnap";
import { useEditorStore } from "../../store/useEditorStore";
import { canvasOf } from "../../types/editor";
import { ContextMenu } from "../ContextMenu/ContextMenu";
import { CanvasGrid } from "./CanvasGrid";
import { ColumnGuides } from "./ColumnGuides";
import { PlacedFigure } from "./PlacedFigure";
import { HorizontalRuler, VerticalRuler } from "./Rulers";
import { SnapGuides } from "./SnapGuides";
import { unionFigureBox } from "./canvasPan";
import { useZoomPan } from "./useZoomPan";
import { gettext } from "@scitex/sdk/ui/ts/_base/gettext.ts";

// Fit the unscaled rendered footprints, including captions beneath the images.
function measurePlacedFigures(page: HTMLDivElement | null) {
  if (!page) return null;
  return unionFigureBox(
    Array.from(page.querySelectorAll<HTMLElement>(":scope > .placed-figure"), (figure) => ({
      x: figure.offsetLeft,
      y: figure.offsetTop,
      imgSize: { width: figure.offsetWidth, height: figure.offsetHeight },
    })),
  );
}

// ── Main Canvas ──────────────────────────────────────────────
export function Canvas({ active = true }: { active?: boolean }) {
  const {
    placedFigures,
    selectedFigureId,
    rulerUnit,
    toggleRulerUnit,
    showRulers,
    selectFigure,
    darkMode,
    activeSnapGuides,
  } = useEditorStore();
  // A page retains its identity when its last selected panel is deselected.
  // With several pages and no selection, keep the mixed-board fallback.
  const selectedCanvasKey = (() => {
    const selected = placedFigures.find((figure) => figure.id === selectedFigureId);
    if (selected) return canvasOf(selected);

    const first = placedFigures[0];
    if (!first) return null;
    const key = canvasOf(first);
    return placedFigures.every((figure) => canvasOf(figure) === key) ? key : null;
  })();
  const canvasFigures = useMemo(
    () => selectedCanvasKey
      ? placedFigures.filter((f) => canvasOf(f) === selectedCanvasKey)
      : placedFigures,
    [placedFigures, selectedCanvasKey],
  );

  const {
    menu,
    show: showContextMenu,
    hide: hideContextMenu,
  } = useContextMenu();

  // ── Marquee selection state ───────────────────────────
  const [marquee, setMarquee] = useState<{
    x1: number;
    y1: number;
    x2: number;
    y2: number;
  } | null>(null);
  const canvasRef = useRef<HTMLDivElement>(null);

  const outerRef = useRef<HTMLDivElement>(null);
  const {
    zoom,
    zoomIn,
    zoomOut,
    zoomToFit,
    zoomToContent,
    resetView,
    transformStyle,
    isPanning,
    handleRulerMouseDown,
    handleRulerDoubleClick,
  } = useZoomPan(outerRef, selectedCanvasKey);

  const fitPublicationPage = useCallback(() => {
    const page = canvasRef.current;
    const frame = page?.parentElement;
    if (!page || !frame) return false;
    return zoomToContent(
      {
        x: -page.offsetLeft,
        y: -page.offsetTop,
        w: frame.offsetWidth,
        h: frame.offsetHeight,
      },
      "width",
    );
  }, [zoomToContent]);

  const handleKeyboardZoom = useCallback((action: "in" | "out" | "reset") => {
    if (action === "reset") return fitPublicationPage();
    else if (action === "in") zoomIn();
    else zoomOut();
  }, [fitPublicationPage, zoomIn, zoomOut]);
  useScopedZoom(outerRef, handleKeyboardZoom, active);

  // Expose zoom controls to store for toolbar access
  const fitCanvas = useCallback(() => {
    // The page contains only the selected canvas's figures.
    const box = measurePlacedFigures(canvasRef.current);
    if (box) zoomToContent(box);
    else zoomToFit(CANVAS_W, CANVAS_H);
  }, [zoomToContent, zoomToFit]);

  useEffect(() => {
    useEditorStore.setState({
      zoomControls: { zoomIn, zoomOut, zoomToFit: fitCanvas, resetView },
    });
  }, [zoomIn, zoomOut, fitCanvas, resetView]);

  // Fit the publication page to the pane width on first arrival. Panels keep their relative
  // size on the page; the toolbar can zoom in to their occupied area.
  const figuresKey = canvasFigures.map((figure) => figure.id).join("|");
  useEffect(() => {
    const outer = outerRef.current;
    if (!active || !outer) return;

    const fitWhenReady = () => {
      const store = useEditorStore.getState();
      if (selectedCanvasKey && store.canvasViews[selectedCanvasKey]) {
        if (store.canvasFitKey !== figuresKey) store.setCanvasFitKey(figuresKey);
        return true;
      }
      if (store.canvasFitKey === figuresKey) return true;
      const fitted = fitPublicationPage();
      if (!fitted) return false;
      store.setCanvasFitKey(figuresKey);
      return true;
    };

    if (fitWhenReady()) return;
    const observer = new ResizeObserver(() => {
      if (fitWhenReady()) observer.disconnect();
    });
    observer.observe(outer);
    return () => observer.disconnect();
  }, [active, figuresKey, selectedCanvasKey, fitPublicationPage]);

  // Mousedown on empty canvas → the view pans (useZoomPan reads the same
  // mousedown). Shift+left-drag keeps the marquee for rubber-band selection, and
  // a plain click (no movement) still clears the figure selection the way the
  // marquee's click branch used to.
  const handleCanvasMouseDown = useCallback(
    (e: React.MouseEvent) => {
      if (e.button !== 0) return;
      // Only start on the canvas itself, not on child elements
      if (e.target !== e.currentTarget) return;

      if (!e.shiftKey) {
        const startX = e.clientX;
        const startY = e.clientY;
        const handleUp = (ev: MouseEvent) => {
          document.removeEventListener("mouseup", handleUp);
          if (Math.abs(ev.clientX - startX) + Math.abs(ev.clientY - startY) < 4) {
            selectFigure(null);
          }
        };
        document.addEventListener("mouseup", handleUp);
        return;
      }

      const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
      const startX = (e.clientX - rect.left) / zoom;
      const startY = (e.clientY - rect.top) / zoom;

      setMarquee({ x1: startX, y1: startY, x2: startX, y2: startY });

      const handleMove = (ev: MouseEvent) => {
        const curX = (ev.clientX - rect.left) / zoom;
        const curY = (ev.clientY - rect.top) / zoom;
        setMarquee({ x1: startX, y1: startY, x2: curX, y2: curY });
      };

      const handleUp = (ev: MouseEvent) => {
        const endX = (ev.clientX - rect.left) / zoom;
        const endY = (ev.clientY - rect.top) / zoom;
        const selX = Math.min(startX, endX);
        const selY = Math.min(startY, endY);
        const selW = Math.abs(endX - startX);
        const selH = Math.abs(endY - startY);

        if (selW > 5 || selH > 5) {
          // Marquee drag — select intersecting figures on THIS canvas only.
          // Hidden figures on other canvases share coordinates but are not
          // visible, so they must never be selected by a drag here.
          const state = useEditorStore.getState();
          const sel = state.placedFigures.find(
            (f) => f.id === state.selectedFigureId,
          );
          const visible = sel
            ? state.placedFigures.filter((f) => canvasOf(f) === canvasOf(sel))
            : state.placedFigures;
          const ids = visible
            .filter((fig) => {
              const fx = fig.x;
              const fy = fig.y;
              const fw = fig.imgSize.width;
              const fh = fig.imgSize.height;
              return (
                fx < selX + selW &&
                fx + fw > selX &&
                fy < selY + selH &&
                fy + fh > selY
              );
            })
            .map((fig) => fig.id);
          if (ids.length > 0) {
            useEditorStore.setState({
              selectedFigureIds: ids,
              selectedFigureId: ids[0],
              selectedElement: null,
              selectedBbox: null,
            });
          } else {
            selectFigure(null);
          }
        } else {
          // Simple click — deselect all
          selectFigure(null);
        }

        setMarquee(null);
        document.removeEventListener("mousemove", handleMove);
        document.removeEventListener("mouseup", handleUp);
      };

      document.addEventListener("mousemove", handleMove);
      document.addEventListener("mouseup", handleUp);
    },
    [zoom, selectFigure],
  );

  // Right-click on canvas → context menu (no figure selected)
  const handleCanvasContextMenu = useCallback(
    (e: React.MouseEvent) => {
      showContextMenu(e, null);
    },
    [showContextMenu],
  );

  // Right-click on figure → context menu with figure ID
  const handleFigureContextMenu = useCallback(
    (e: React.MouseEvent, figureId: string) => {
      showContextMenu(e, figureId);
    },
    [showContextMenu],
  );

  return (
    <div
      className={`canvas-outer${isPanning ? " panning" : ""}`}
      ref={outerRef}
      tabIndex={0}
      aria-label={gettext("Figure canvas")}
    >
      {/* The entire rulers-area transforms together (vis_app architecture).
          Toggle Rulers collapses the ruler tracks: the toggle used to flip
          store state nothing read, so the button lied (operator batch
          apps-figrecipe-ui-feedback-20261023 item 4). */}
      <div
        className={`vis-rulers-area${showRulers ? "" : " rulers-hidden"}`}
        style={transformStyle}
      >
        {/* Top row: corner-tl | ruler-h | corner-tr */}
        <div
          className="ruler-corner ruler-corner--tl"
          onClick={toggleRulerUnit}
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
          title={`Units: ${rulerUnit} (click to toggle)`}
        >
          {rulerUnit}
        </div>
        <HorizontalRuler
          canvasWidth={CANVAS_W}
          dpi={DPI}
          gridArea="ruler-h"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />
        <div
          className="ruler-corner ruler-corner--tr"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />

        {/* Middle row: ruler-v | canvas | ruler-r */}
        <VerticalRuler
          canvasHeight={CANVAS_H}
          dpi={DPI}
          gridArea="ruler-v"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />
        <div
          ref={canvasRef}
          className="vis-canvas-container"
          data-canvas-theme={darkMode ? "dark" : "light"}
          style={{ width: CANVAS_W, height: CANVAS_H }}
          onMouseDown={handleCanvasMouseDown}
          onContextMenu={handleCanvasContextMenu}
        >
          {/* Grid first: it is the page ruling, everything else sits on it */}
          <CanvasGrid zoom={zoom} dark={darkMode} />
          {/* Dotted journal-column guides (0.5 / 1.5 col): layout aids that
              pan/zoom with the page and never intercept pointer input. */}
          <ColumnGuides />
          {canvasFigures.length === 0 ? (
            <div className="canvas-empty">
              <p>{gettext("No figure loaded")}</p>
              <p className="canvas-empty__hint">
                {gettext("Select a file from the browser or create a new figure")}
              </p>
            </div>
          ) : (
            <>
              {canvasFigures.map((fig, idx) => (
                <PlacedFigure
                  key={fig.id}
                  figure={fig}
                  zoom={zoom}
                  figureIndex={idx}
                  onContextMenu={handleFigureContextMenu}
                />
              ))}
              <SnapGuides
                guides={activeSnapGuides}
                canvasWidth={CANVAS_W}
                canvasHeight={CANVAS_H}
              />
            </>
          )}
          {marquee && (
            <div
              className="marquee-selection"
              style={{
                left: Math.min(marquee.x1, marquee.x2),
                top: Math.min(marquee.y1, marquee.y2),
                width: Math.abs(marquee.x2 - marquee.x1),
                height: Math.abs(marquee.y2 - marquee.y1),
              }}
            />
          )}
        </div>
        <VerticalRuler
          canvasHeight={CANVAS_H}
          dpi={DPI}
          gridArea="ruler-r"
          mirror
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />

        {/* Bottom row: corner-bl | ruler-b | corner-br */}
        <div
          className="ruler-corner ruler-corner--bl"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />
        <HorizontalRuler
          canvasWidth={CANVAS_W}
          dpi={DPI}
          gridArea="ruler-b"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />
        <div
          className="ruler-corner ruler-corner--br"
          onMouseDown={handleRulerMouseDown}
          onDoubleClick={handleRulerDoubleClick}
        />
      </div>

      {/* Zoom indicator — fixed in outer container */}
      <div className="canvas-zoom-indicator visible">
        {Math.round(zoom * 100)}%
      </div>

      {/* Context menu overlay */}
      {menu.visible && (
        <ContextMenu
          x={menu.x}
          y={menu.y}
          figureId={menu.figureId}
          onClose={hideContextMenu}
        />
      )}
    </div>
  );
}
