/** Save button feedback: the button itself reads "Saved" for a moment.
 *
 * The save toast is transient and sits away from the button, so a user who
 * clicked Save could miss it and see nothing change. The button now confirms
 * in place. Success is read from the store's toast, which `save` sets to
 * "success" only when the server wrote the file (errors stay "error").
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useEditorStore } from "../../store/useEditorStore";

export const SAVED_FLASH_MS = 2500;

export function useSaveFlash(save: () => Promise<void>): [boolean, () => Promise<void>] {
  const [saved, setSaved] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);
  const run = useCallback(async () => {
    setSaved(false);
    await save();
    if (useEditorStore.getState().toast?.type !== "success") return;
    setSaved(true);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setSaved(false), SAVED_FLASH_MS);
  }, [save]);
  return [saved, run];
}
