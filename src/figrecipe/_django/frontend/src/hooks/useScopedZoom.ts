import { useEffect, type RefObject } from "react";

type ZoomAction = "in" | "out" | "reset";
type ZoomHandler = (
  action: ZoomAction,
  point: { x: number; y: number } | null | undefined,
  detail: { source: "keyboard" | "escape" | "wheel" | "pinch" },
) => boolean | void;

interface ScopedZoomModule {
  bindScopedZoom(
    surface: HTMLElement,
    handle: ZoomHandler,
    signal: AbortSignal,
    options?: { keyboardOnly?: boolean },
  ): void;
}

function sdkZoom(surface: HTMLElement): Promise<ScopedZoomModule> | undefined {
  const url = surface.closest<HTMLElement>("[data-scoped-zoom-url]")?.dataset.scopedZoomUrl;
  if (url) return import(/* @vite-ignore */ url);
}

/** Take only keyboard zoom. Preview and Canvas already handle wheel and touch. */
export function useScopedZoom(
  surfaceRef: RefObject<HTMLElement>,
  handle: ZoomHandler,
  active: boolean,
): void {
  useEffect(() => {
    const surface = surfaceRef.current;
    if (!active || !surface) return;
    const controller = new AbortController();
    sdkZoom(surface)?.then(
      ({ bindScopedZoom }) => bindScopedZoom(surface, handle, controller.signal, { keyboardOnly: true }),
      (error) => console.error("Could not load the SDK pane zoom module.", error),
    );
    return () => controller.abort();
  }, [surfaceRef, handle, active]);
}

/** Keep existing CSS zoom bounds and preferences for the worksheet and Details. */
export function useEditorPaneZoom(editorRef: RefObject<HTMLElement>): void {
  useEffect(() => {
    const editor = editorRef.current;
    if (!editor) return;
    const controller = new AbortController();
    sdkZoom(editor)?.then(({ bindScopedZoom }) => {
      if (controller.signal.aborted) return;
      for (const [selector, key] of [
        [".data-page", "figrecipe-table-zoom"],
        [".split-pane-right", "figrecipe-props-zoom"],
      ]) {
        const pane = editor.querySelector<HTMLElement>(selector);
        if (!pane) continue;
        let initial = 1;
        try {
          const saved = Number(localStorage.getItem(key));
          if (saved >= 0.7 && saved <= 1.6) initial = saved;
        } catch {
          // Restricted storage still allows a temporary zoom.
        }
        pane.style.zoom = String(initial);
        bindScopedZoom(pane, (action, _point, { source }) => {
          if (source === "escape") return false;
          const current = Number(pane.style.zoom || 1);
          const step = action === "in" ? 0.05 : -0.05;
          const next = action === "reset" ? 1 : Math.min(1.6, Math.max(0.7,
            Math.round((current + step) * 100) / 100));
          pane.style.zoom = String(next);
          try { localStorage.setItem(key, String(next)); } catch {
            // The current pane still zooms when storage is restricted.
          }
        }, controller.signal);
      }
    }, (error) => console.error("Could not load the SDK pane zoom module.", error));
    return () => controller.abort();
  }, [editorRef]);
}
