/** Recipes the open project already holds, as entries the editor can open.
 *
 * An empty canvas used to say "No figures yet" and point at a file tree,
 * but a host page need not show one: a Hub project made from a template
 * ships `figures/sample_plot.yaml` and the editor still read as empty, with
 * no way to reach the recipe. `api/files` already lists every recipe in the
 * project; this module turns that tree into the entries the empty states
 * offer, so a project's own figures are always one click away.
 *
 * Pure and dependency-free (no React, no DOM, no @scitex/sdk/ui), so it runs
 * under `node --experimental-strip-types` like the other decision modules.
 */

import type { FileTreeItem } from "../../types/editor";

export interface ProjectRecipeEntry {
  /** Project-relative recipe path, exactly as `api/switch` accepts it. */
  path: string;
  /** File name shown on the button, e.g. `sample_plot.yaml`. */
  label: string;
  /** True when a rendered `.png` sits next to the recipe. */
  hasImage: boolean;
}

/** Every recipe file in the tree, depth-first in the server's order. */
export function projectRecipeEntries(
  tree: FileTreeItem[] | null | undefined,
): ProjectRecipeEntry[] {
  const entries: ProjectRecipeEntry[] = [];
  const walk = (items: FileTreeItem[]) => {
    for (const item of items) {
      if (item.type === "directory") {
        walk(item.children ?? []);
      } else if (/\.ya?ml$/i.test(item.path)) {
        entries.push({
          path: item.path,
          label: item.name || (item.path.split("/").pop() ?? item.path),
          hasImage: item.has_image === true,
        });
      }
    }
  };
  walk(Array.isArray(tree) ? tree : []);
  return entries;
}
