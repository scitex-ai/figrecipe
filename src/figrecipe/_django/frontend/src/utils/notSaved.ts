/** What the person reads when a change is on the screen but not in the recipe. */

/** Translated where it is shown; the entry is in locale/ja/djangojs.po. */
export const NOT_SAVED =
  "The change is shown but not saved. A file beside this recipe may be a link or read-only.";

export interface SaveAnswer {
  /** The server sends false when it could not write the recipe. */
  saved?: boolean;
}

export function wasNotSaved(answer: SaveAnswer | null | undefined): boolean {
  return answer?.saved === false;
}
