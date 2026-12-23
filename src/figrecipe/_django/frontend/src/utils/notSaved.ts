/** What the person reads when a change is on the screen but not in the recipe. */

/** Translated where it is shown; the entry is in locale/ja/djangojs.po. */
export const NOT_SAVED =
  "The change is shown but not saved. A file beside this recipe may be a link or read-only.";

/** Translated where it is shown, as above. */
export const NOT_KEPT =
  "The change is shown now, but a recipe does not keep it.";

export interface SaveAnswer {
  /** The recipe format has no place for this change. */
  kept?: boolean;
  /** The server sends false when it could not write the recipe. */
  saved?: boolean;
}

export function wasNotSaved(answer: SaveAnswer | null | undefined): boolean {
  return answer?.saved === false;
}

/** The message for an answer, or null when the change was saved. */
export function notSavedMessage(answer: SaveAnswer | null | undefined): string | null {
  if (!wasNotSaved(answer)) return null;
  return answer?.kept === false ? NOT_KEPT : NOT_SAVED;
}
