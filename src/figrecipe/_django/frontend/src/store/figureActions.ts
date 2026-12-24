/** Figure composition actions — add/remove/select/move/align placed figures. */

import { api, ApiSessionExpired, apiSessionId, isApiSessionCurrent, setRecipe } from "../api/client";
import { DPI, getPanelBboxes } from "../hooks/useSnap";
import { prepareUndoState, pushUndoState } from "../hooks/useUndoRedo";
import { newId } from "../utils/newId";
import { relativeToWorkingDir, setRecipeInUrl } from "./recipeUrl";
import type {
  BBox,
  PlacedFigure,
  PreviewResponse,
  TabData,
} from "../types/editor";
import { canvasOf } from "../types/editor";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

type Get = () => {
  placedFigures: PlacedFigure[];
  selectedFigureId: string | null;
  selectedFigureIds: string[];
  selectedElement: string | null;
  selectedBbox: BBox | null;
  workingDir: string | null;
  currentFile: string | null;
  darkMode: boolean;
  datatableTabs: Record<string, TabData>;
  activeTabId: string | null;
  showToast: (msg: string, type?: "info" | "success" | "error") => void;
  loadFiles: () => Promise<void>;
  loadDatatable: () => Promise<void>;
  loadPanelPositions: () => Promise<void>;
  loadHitmap: () => Promise<void>;
  selectFigure: (id: string | null) => void;
};
type Set = (
  partial:
    | Partial<ReturnType<Get>>
    | ((s: ReturnType<Get>) => Partial<ReturnType<Get>>),
) => void;

export function createFigureActions(set: Set, get: Get) {
  return {
    addFigure: async (path: string, canvasKey?: string) => {
      const { placedFigures } = get();
      // The tree and the gallery name a recipe relative to the working
      // directory, a placed panel carries the server's full path: compare
      // both in one form. A panel of ANOTHER figure does not count when a
      // canvas is asked for, so a figure can still be composed into it.
      const findPlaced = (name: string) => {
        const { placedFigures: placed, workingDir } = get();
        const file = relativeToWorkingDir(name, workingDir);
        return placed.find((f) =>
          relativeToWorkingDir(f.path, workingDir) === file &&
          (!canvasKey || canvasOf(f) === canvasKey));
      };
      const showPlaced = (figure: PlacedFigure) => {
        get().selectFigure(figure.id);
        get().showToast(interpolate(gettext("Already on canvas: %s"), [path]), "info");
      };
      // The very same name counts on every canvas, as it always did.
      const existing = placedFigures.find((f) => f.path === path) ?? findPlaced(path);
      if (existing) {
        showPlaced(existing);
        return;
      }
      // 1 Figure = 1 Canvas: a new placement lands on the explicitly
      // requested canvas (gallery add, + panel), otherwise it opens its
      // own canvas keyed by its recipe path.
      const canvas = canvasKey ?? path;

      let session = apiSessionId();
      set({ loading: true } as never);
      try {
        const data = await api.post<
          PreviewResponse & {
            color_map?: Record<string, unknown>;
            working_dir?: string;
            recipe_path?: string;
          }
        >(`api/switch?dpi=${DPI}`, { path, dark_mode: get().darkMode });

        if (data.working_dir) set({ workingDir: data.working_dir });
        const wd = data.working_dir || get().workingDir;
        const fullPath = data.recipe_path || (path.startsWith("/") || !wd ? path : `${wd}/${path}`);

        // Only the server knows where a linked file or folder really is.
        const same = findPlaced(fullPath);
        if (same) {
          set((s) => ({
            placedFigures: s.placedFigures.map((f) => f.id === same.id
              ? { ...f, previewImage: data.image, bboxes: data.bboxes, imgSize: data.img_size }
              : f),
          }));
          showPlaced(same);
          session = apiSessionId();
          return;
        }

        let nextY = 0;
        const siblings = placedFigures.filter((f) => canvasOf(f) === canvas);
        for (const fig of siblings) {
          const bottom = fig.y + fig.imgSize.height;
          if (bottom > nextY) nextY = bottom;
        }
        if (siblings.length > 0) nextY += 20;

        const newFig: PlacedFigure = {
          id: newId(),
          path: fullPath,
          canvasKey: canvasKey ?? fullPath,
          x: 0,
          y: nextY,
          previewImage: data.image,
          bboxes: data.bboxes,
          imgSize: data.img_size,
          panelLetter: String.fromCharCode(65 + siblings.length),
        };

        set((s) => ({
          placedFigures: [...s.placedFigures, newFig],
          selectedFigureId: newFig.id,
          currentFile: fullPath,
          activeTabId: null,
        }));

        setRecipe(fullPath);
        session = apiSessionId();
        setRecipeInUrl(fullPath, wd);

        get().showToast(interpolate(gettext("Added: %s"), [path]), "success");
        pushUndoState();
        get().loadFiles();
        get().loadDatatable();
        get().loadPanelPositions();
        // api/switch resets the server's hitmap cache, so the raster is now a
        // picture of THIS recipe and must be re-fetched: the previous figure's
        // raster depicts a different one and is inert on this figure.
        get().loadHitmap();
      } catch (e) {
        if (e instanceof ApiSessionExpired) return;
        console.error("[Editor] Failed to add figure:", e);
        get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
      } finally {
        if (isApiSessionCurrent(session)) set({ loading: false } as never);
      }
    },

    removeFigure: (id: string | string[]) => {
      prepareUndoState();
      const ids = new Set(Array.isArray(id) ? id : [id]);
      set((s) => {
        const figure = s.placedFigures.find((f) => f.id === s.selectedFigureId && ids.has(f.id));
        const remaining = s.placedFigures.filter((f) => !ids.has(f.id));

        // Removing placements never deletes their source data or recipes.
        const updatedTabs = s.datatableTabs;
        const activeTabId = s.activeTabId;

        // Renumber panel letters within each canvas separately: letters
        // restart on every canvas (1 Figure = 1 Canvas).
        const perCanvas = new Map<string, number>();
        const relabeled = remaining.map((f) => {
          const key = canvasOf(f);
          const n = perCanvas.get(key) ?? 0;
          perCanvas.set(key, n + 1);
          return { ...f, panelLetter: String.fromCharCode(65 + n) };
        });
        // Selection follows the removed figure's canvas: first remaining
        // panel on the same canvas, else the first remaining figure.
        let selectedFigureId = s.selectedFigureId;
        let selectedFigureIds = s.selectedFigureIds.filter((fid) => !ids.has(fid));
        let selectedElement = s.selectedElement;
        let selectedBbox = s.selectedBbox;
        if (s.selectedFigureId && ids.has(s.selectedFigureId)) {
          const removedCanvas = figure ? canvasOf(figure) : null;
          const sameCanvas = removedCanvas
            ? relabeled.filter((f) => canvasOf(f) === removedCanvas)
            : [];
          const next = sameCanvas[0] ?? relabeled[0] ?? null;
          selectedFigureId = next ? next.id : null;
          selectedFigureIds = next ? [next.id] : [];
          selectedElement = null;
          selectedBbox = null;
        }
        return {
          placedFigures: relabeled,
          selectedFigureId,
          selectedFigureIds,
          selectedElement,
          selectedBbox,
          datatableTabs: updatedTabs,
          activeTabId,
        };
      });
      const selected = get().placedFigures.find(panel => panel.id === get().selectedFigureId);
      if (selected) {
        setRecipe(selected.path);
        const table = Object.values(get().datatableTabs).find(tab => tab.panelPath === selected.path);
        set({currentFile: selected.path, activeTabId: table?.id ?? null});
      }
      pushUndoState();
    },

    /** Reassign A, B, C... by spatial position (top-left first), per canvas:
     *  letters restart on every figure's canvas. */
    reorderPanelLetters: () => {
      set((s) => {
        const idToLetter = new Map<string, string>();
        const byCanvas = new Map<string, typeof s.placedFigures>();
        for (const f of s.placedFigures) {
          const key = canvasOf(f);
          const group = byCanvas.get(key);
          if (group) group.push(f);
          else byCanvas.set(key, [f]);
        }
        byCanvas.forEach((group) => {
          const sorted = [...group].sort((a, b) =>
            a.y !== b.y ? a.y - b.y : a.x - b.x,
          );
          sorted.forEach((f, i) =>
            idToLetter.set(f.id, String.fromCharCode(65 + i)),
          );
        });
        return {
          placedFigures: s.placedFigures.map((f) => ({
            ...f,
            panelLetter: idToLetter.get(f.id) ?? f.panelLetter,
          })),
        };
      });
      pushUndoState();
    },

    selectFigure: (id: string | null) => {
      const panel = get().placedFigures.find(figure => figure.id === id);
      if (panel && panel.path !== get().currentFile) {
        setRecipe(panel.path);
        set({currentFile: panel.path});
        void get().loadDatatable();
        void get().loadHitmap();
      }
      const table = panel ? Object.values(get().datatableTabs).find(tab => tab.panelPath === panel.path) : null;
      set({
        selectedFigureId: id,
        selectedFigureIds: id ? [id] : [],
        ...(panel ? {activeTabId: table?.id ?? null} : {}),
        selectedElement: null,
        selectedBbox: null,
      } as never);
    },

    moveFigure: (id: string, x: number, y: number) => {
      set((s) => {
        const moved = s.placedFigures.find((f) => f.id === id);
        if (!moved) return {};
        const dx = x - moved.x;
        const dy = y - moved.y;

        // Move grouped siblings together
        return {
          placedFigures: s.placedFigures.map((f) => {
            if (f.id === id) return { ...f, x, y };
            if (moved.groupId && f.groupId === moved.groupId) {
              return { ...f, x: f.x + dx, y: f.y + dy };
            }
            return f;
          }),
        };
      });
      pushUndoState();
    },

    /** Group selected figures (or all if none selected). */
    groupFigures: (ids: string[]) => {
      if (ids.length < 2) return;
      const groupId = newId();
      set((s) => ({
        placedFigures: s.placedFigures.map((f) =>
          ids.includes(f.id) ? { ...f, groupId } : f,
        ),
      }));
      pushUndoState();
    },

    /** Ungroup figures by group ID. */
    ungroupFigures: (groupId: string) => {
      set((s) => ({
        placedFigures: s.placedFigures.map((f) =>
          f.groupId === groupId ? { ...f, groupId: undefined } : f,
        ),
      }));
      pushUndoState();
    },

    /** Align all figures by figure edge or axes edge. */
    alignFigures: (
      mode:
        | "left"
        | "right"
        | "top"
        | "bottom"
        | "center-h"
        | "center-v"
        | "axes-left"
        | "axes-right"
        | "axes-top"
        | "axes-bottom",
    ) => {
      const { placedFigures } = get();
      if (placedFigures.length < 2) return;

      // Helper: get reference value from first figure
      const first = placedFigures[0];
      const firstPanels = getPanelBboxes(first);
      const firstPanel = firstPanels[0];

      let refValue: number;
      switch (mode) {
        case "left":
          refValue = first.x;
          break;
        case "right":
          refValue = first.x + first.imgSize.width;
          break;
        case "top":
          refValue = first.y;
          break;
        case "bottom":
          refValue = first.y + first.imgSize.height;
          break;
        case "center-h":
          refValue = first.x + first.imgSize.width / 2;
          break;
        case "center-v":
          refValue = first.y + first.imgSize.height / 2;
          break;
        case "axes-left":
          refValue = firstPanel ? first.x + firstPanel.x : first.x;
          break;
        case "axes-right":
          refValue = firstPanel
            ? first.x + firstPanel.x + firstPanel.width
            : first.x + first.imgSize.width;
          break;
        case "axes-top":
          refValue = firstPanel ? first.y + firstPanel.y : first.y;
          break;
        case "axes-bottom":
          refValue = firstPanel
            ? first.y + firstPanel.y + firstPanel.height
            : first.y + first.imgSize.height;
          break;
        default:
          return;
      }

      set((s) => ({
        placedFigures: s.placedFigures.map((fig) => {
          const panels = getPanelBboxes(fig);
          const panel = panels[0];

          switch (mode) {
            case "left":
              return { ...fig, x: refValue };
            case "right":
              return { ...fig, x: refValue - fig.imgSize.width };
            case "top":
              return { ...fig, y: refValue };
            case "bottom":
              return { ...fig, y: refValue - fig.imgSize.height };
            case "center-h":
              return { ...fig, x: refValue - fig.imgSize.width / 2 };
            case "center-v":
              return { ...fig, y: refValue - fig.imgSize.height / 2 };
            case "axes-left":
              return {
                ...fig,
                x: panel ? refValue - panel.x : refValue,
              };
            case "axes-right":
              return {
                ...fig,
                x: panel
                  ? refValue - panel.x - panel.width
                  : refValue - fig.imgSize.width,
              };
            case "axes-top":
              return {
                ...fig,
                y: panel ? refValue - panel.y : refValue,
              };
            case "axes-bottom":
              return {
                ...fig,
                y: panel
                  ? refValue - panel.y - panel.height
                  : refValue - fig.imgSize.height,
              };
            default:
              return fig;
          }
        }),
      }));
      pushUndoState();
    },

    /** Distribute figures evenly. */
    distributeFigures: (direction: "horizontal" | "vertical") => {
      const { placedFigures } = get();
      if (placedFigures.length < 3) return;

      const sorted = [...placedFigures].sort((a, b) =>
        direction === "horizontal" ? a.x - b.x : a.y - b.y,
      );

      const first = sorted[0];
      const last = sorted[sorted.length - 1];

      if (direction === "horizontal") {
        const totalSpan = last.x + last.imgSize.width - first.x;
        const totalFigWidth = sorted.reduce(
          (sum, f) => sum + f.imgSize.width,
          0,
        );
        const gap = (totalSpan - totalFigWidth) / (sorted.length - 1);

        let currentX = first.x;
        const updates = new Map<string, number>();
        for (const fig of sorted) {
          updates.set(fig.id, currentX);
          currentX += fig.imgSize.width + gap;
        }

        set((s) => ({
          placedFigures: s.placedFigures.map((f) => {
            const newX = updates.get(f.id);
            return newX !== undefined ? { ...f, x: newX } : f;
          }),
        }));
      } else {
        const totalSpan = last.y + last.imgSize.height - first.y;
        const totalFigHeight = sorted.reduce(
          (sum, f) => sum + f.imgSize.height,
          0,
        );
        const gap = (totalSpan - totalFigHeight) / (sorted.length - 1);

        let currentY = first.y;
        const updates = new Map<string, number>();
        for (const fig of sorted) {
          updates.set(fig.id, currentY);
          currentY += fig.imgSize.height + gap;
        }

        set((s) => ({
          placedFigures: s.placedFigures.map((f) => {
            const newY = updates.get(f.id);
            return newY !== undefined ? { ...f, y: newY } : f;
          }),
        }));
      }
      pushUndoState();
    },
  };
}
