/** Save / Restore / Style / Theme actions — extracted from editor store. */

import { api, ApiSessionExpired, apiSessionId, isApiSessionCurrent } from "../api/client";
import type {
  PlacedFigure,
  PreviewResponse,
  StyleOverrides,
} from "../types/editor";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";
import { composedName, exportTarget } from "../components/ExportDialog/exportTarget";
import { relativeToWorkingDir } from "./recipeUrl";

type Get = () => {
  placedFigures: PlacedFigure[];
  selectedFigureId: string | null;
  workingDir: string | null;
  darkMode: boolean;
  overrides: StyleOverrides;
  showToast: (msg: string, type?: "info" | "success" | "error") => void;
};
type Set = (
  partial:
    | Partial<ReturnType<Get> & { loading: boolean; currentTheme: string }>
    | ((
        s: ReturnType<Get> & { loading: boolean; currentTheme: string },
      ) => Partial<
        ReturnType<Get> & { loading: boolean; currentTheme: string }
      >),
) => void;

/** Build the figures payload for compose, including preview images. */
function buildComposePayload(get: Get, placedFigures: PlacedFigure[]) {
  const { workingDir, darkMode } = get();
  const figures = placedFigures.map((f) => ({
    path: f.path,
    x: f.x,
    y: f.y,
    width: f.imgSize.width,
    height: f.imgSize.height,
    image: f.previewImage,
    panel_letter: f.panelLetter,
    panel_letter_pos: f.panelLetterPos,
  }));
  return { figures, working_dir: workingDir, dark_mode: darkMode };
}

export function createPersistActions(set: Set, get: Get) {
  return {
    switchTheme: async (theme: string) => {
      const session = apiSessionId();
      set({ loading: true });
      try {
        const data = await api.post<PreviewResponse & { theme: string }>(
          "switch_theme",
          { theme },
        );
        const selId = get().selectedFigureId;
        if (selId) {
          set((s) => ({
            placedFigures: s.placedFigures.map((f) =>
              f.id === selId
                ? {
                    ...f,
                    previewImage: data.image,
                    bboxes: data.bboxes,
                    imgSize: data.img_size,
                  }
                : f,
            ),
            currentTheme: theme,
          }));
        } else {
          set({ currentTheme: theme });
        }
        get().showToast(interpolate(gettext("Theme: %s"), [theme]), "success");
      } catch (e) {
        if (e instanceof ApiSessionExpired) return;
        console.error("[Editor] Failed to switch theme:", e);
        get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
      } finally {
        if (isApiSessionCurrent(session)) set({ loading: false });
      }
    },

    updateOverrides: async (overrides: StyleOverrides) => {
      const session = apiSessionId();
      set({ loading: true });
      try {
        const data = await api.post<PreviewResponse>("update", { overrides });
        const selId = get().selectedFigureId;
        if (selId) {
          set((s) => ({
            placedFigures: s.placedFigures.map((f) =>
              f.id === selId
                ? {
                    ...f,
                    previewImage: data.image,
                    bboxes: data.bboxes,
                    imgSize: data.img_size,
                  }
                : f,
            ),
            overrides: { ...get().overrides, ...overrides },
          }));
        }
      } catch (e) {
        if (e instanceof ApiSessionExpired) return;
        console.error("[Editor] Failed to update:", e);
        get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
      } finally {
        if (isApiSessionCurrent(session)) set({ loading: false });
      }
    },

    save: async () => {
      const { placedFigures } = get();
      if (placedFigures.length === 0) {
        try {
          await api.post("save", { overrides: get().overrides });
          get().showToast(gettext("Saved"), "success");
        } catch (e) {
        if (e instanceof ApiSessionExpired) return;
          console.error("[Editor] Failed to save:", e);
          get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
        }
        return;
      }
      const session = apiSessionId();
      set({ loading: true });
      try {
        const target = exportTarget(placedFigures, get().selectedFigureId);
        if (target.panels.length === 1) {
          // A figure of one panel is its own file. A second, composed picture of
          // it stood beside it in the paper's list of figures.
          const own = await api.post<{ image_path?: string }>(
            "save", { overrides: get().overrides });
          const file = relativeToWorkingDir(own.image_path || target.panels[0].path, get().workingDir);
          get().showToast(interpolate(gettext("Saved: %s"), [file]), "success");
          return;
        }
        const payload = buildComposePayload(get, target.panels);
        const result = await api.post<{ success: boolean; path: string }>(
          "api/compose",
          { ...payload, filename: composedName(target.figureNumber) },
        );
        // Name the project file, never the server path, so the user can find it.
        const saved = relativeToWorkingDir(result.path, get().workingDir);
        get().showToast(interpolate(gettext("Saved: %s"), [saved]), "success");
      } catch (e) {
        if (e instanceof ApiSessionExpired) return;
        console.error("[Editor] Failed to compose:", e);
        get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
      } finally {
        if (isApiSessionCurrent(session)) set({ loading: false });
      }
    },

    restore: async () => {
      const session = apiSessionId();
      set({ loading: true });
      try {
        const data = await api.post<PreviewResponse>("restore");
        const selId = get().selectedFigureId;
        if (selId) {
          set(
            (s) =>
              ({
                placedFigures: s.placedFigures.map((f) =>
                  f.id === selId
                    ? {
                        ...f,
                        previewImage: data.image,
                        bboxes: data.bboxes,
                        imgSize: data.img_size,
                      }
                    : f,
                ),
                overrides: {} as StyleOverrides,
                selectedElement: null,
                selectedBbox: null,
              }) as never,
          );
        }
        get().showToast(gettext("Restored to original"), "success");
      } catch (e) {
        if (e instanceof ApiSessionExpired) return;
        console.error("[Editor] Failed to restore:", e);
        get().showToast(interpolate(gettext("Error: %s"), [e]), "error");
      } finally {
        if (isApiSessionCurrent(session)) set({ loading: false });
      }
    },
  };
}

/** Build compose export payload (for ExportDialog). */
export function buildExportPayload(
  placedFigures: PlacedFigure[],
  workingDir: string | null,
  darkMode: boolean,
  filename: string,
) {
  return {
    figures: placedFigures.map((f) => ({
      path: f.path,
      x: f.x,
      y: f.y,
      width: f.imgSize.width,
      height: f.imgSize.height,
      image: f.previewImage,
      panel_letter: f.panelLetter,
      panel_letter_pos: f.panelLetterPos,
    })),
    working_dir: workingDir,
    dark_mode: darkMode,
    filename,
  };
}
