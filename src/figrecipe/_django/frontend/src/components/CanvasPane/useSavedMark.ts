/** Save button feedback: the button itself reads "Saved" until the figure changes.
 *
 * The save toast is transient and sits away from the button, and a mark of a few
 * seconds was missed too: people could not tell whether the figure was saved.
 * Success is read from the store's toast, which `save` sets to "success" only
 * when the server wrote the file (errors stay "error"). Every change of the
 * canvas, its pictures included, makes a new `placedFigures`.
 */

import { useCallback, useState } from "react";
import { useEditorStore } from "../../store/useEditorStore";
import type { PlacedFigure } from "../../types/editor";

export function useSavedMark(save: () => Promise<void>): [boolean, () => Promise<void>] {
  const placedFigures = useEditorStore((s) => s.placedFigures);
  const [savedFigures, setSavedFigures] = useState<PlacedFigure[] | null>(null);
  const run = useCallback(async () => {
    setSavedFigures(null);
    // What is on the canvas now is what gets saved, not what comes meanwhile.
    const sent = useEditorStore.getState().placedFigures;
    await save();
    if (useEditorStore.getState().toast?.type === "success") setSavedFigures(sent);
  }, [save]);
  return [savedFigures !== null && savedFigures === placedFigures, run];
}
