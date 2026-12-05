/** The `?recipe=` value shown in the address bar.
 *
 * The server answers with absolute recipe paths (`/app/data/users/<u>/proj/
 * <p>/figures/a.yaml` on a Hub), which leaked the host's directory layout into
 * every shared or bookmarked URL. The address bar carries the path relative to
 * the working directory instead; the server resolves a relative `recipe`
 * against that same directory, so reloading the URL opens the same recipe.
 * A path outside the working directory is kept as given.
 */
export function recipeUrlParam(path: string, workingDir: string | null | undefined): string {
  return relativeToWorkingDir(path, workingDir);
}

/** `path` relative to the working directory; unchanged when outside it.
 * User-facing text names project files this way, never by server path. */
export function relativeToWorkingDir(path: string, workingDir: string | null | undefined): string {
  const root = (workingDir || "").replace(/\/+$/, "");
  if (!root || !path.startsWith(root + "/")) return path;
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
