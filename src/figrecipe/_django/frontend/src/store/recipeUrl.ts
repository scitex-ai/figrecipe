/** The address bar carries a recipe path relative to its working directory.
 * Hosted recipes already arrive in this form. Standalone recipes can still
 * arrive as absolute paths and need to be made relative for reloads.
 */
export function recipeUrlParam(path: string, workingDir: string | null | undefined): string {
  return relativeToWorkingDir(path, workingDir);
}

/** `path` relative to the working directory; unchanged when outside it.
 * User-facing text names project files this way, never by server path. */
export function relativeToWorkingDir(path: string, workingDir: string | null | undefined): string {
  const root = (workingDir || "").replace(/\/+$/, "");
  const absoluteRoot = root.startsWith("/") || /^[A-Za-z]:[\\/]/.test(root);
  if (!absoluteRoot || !path.startsWith(root + "/")) return path;
  return path.slice(root.length + 1);
}

/** Write `recipe` (relative to the working directory) into the address bar. */
export function setRecipeInUrl(
  path: string,
  workingDir: string | null | undefined,
  extra: Record<string, string> = {},
): void {
  const params = new URLSearchParams(window.location.search);
  params.set("recipe", recipeUrlParam(path, workingDir));
  for (const [key, value] of Object.entries(extra)) params.set(key, value);
  window.history.replaceState(null, "", `${window.location.pathname}?${params.toString()}`);
}
