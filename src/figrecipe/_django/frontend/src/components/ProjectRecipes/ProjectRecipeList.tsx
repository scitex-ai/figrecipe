/** ProjectRecipeList — the project's own recipes, offered where the canvas is empty.
 *
 * Rendered by every "No figures yet" surface. It reads the recipe tree the
 * editor already loads from `api/files` and opens a recipe through the same
 * `switchFile` path a file-tree click takes, so it works whether or not the
 * host page shows a tree. Renders `fallback` when the project has no recipe.
 */

import type { ReactNode } from "react";
import { useEditorStore } from "../../store/useEditorStore";
import { projectRecipeEntries } from "./projectRecipes";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

interface ProjectRecipeListProps {
  /** `row`: compact chips for a tab row; `block`: buttons for an empty pane. */
  variant: "row" | "block";
  /** Shown instead when the project holds no recipe. */
  fallback?: ReactNode;
  /** Called after a recipe was asked to open (e.g. to show the canvas). */
  onOpen?: (path: string) => void;
  /** Most entries rendered before a "+N more" note. */
  limit?: number;
}

export function ProjectRecipeList({
  variant,
  fallback = null,
  onOpen,
  limit = 6,
}: ProjectRecipeListProps) {
  const files = useEditorStore((s) => s.files);
  const switchFile = useEditorStore((s) => s.switchFile);
  const entries = projectRecipeEntries(files);
  if (entries.length === 0) return <>{fallback}</>;

  const shown = entries.slice(0, limit);
  const hidden = entries.length - shown.length;
  const open = (path: string) => {
    void switchFile(path);
    onOpen?.(path);
  };

  if (variant === "row") {
    return (
      <span className="project-recipes project-recipes--row">
        {shown.map((entry) => (
          <button
            key={entry.path}
            type="button"
            className="inner-editor__tabhint project-recipes__chip"
            title={interpolate(gettext("Open %s from this project"), [entry.path])}
            onClick={() => open(entry.path)}
          >
            <i className="fas fa-folder-open" aria-hidden="true" /> {entry.label}
          </button>
        ))}
        {hidden > 0 ? (
          <span className="inner-editor__tabhint">
            {interpolate(gettext("+%s more"), [hidden])}
          </span>
        ) : null}
      </span>
    );
  }

  return (
    <div className="project-recipes project-recipes--block">
      <p className="gallery-start-subtitle">
        {gettext("Figures in this project:")}
      </p>
      <div className="gallery-start-actions">
        {shown.map((entry) => (
          <button
            key={entry.path}
            type="button"
            className="gallery-start-primary"
            title={entry.path}
            onClick={() => open(entry.path)}
          >
            <i className="fas fa-folder-open" aria-hidden="true" />
            {interpolate(gettext("Open %s"), [entry.label])}
          </button>
        ))}
      </div>
      {hidden > 0 ? (
        <p className="gallery-start-subtitle">
          {interpolate(gettext("+%s more"), [hidden])}
        </p>
      ) : null}
    </div>
  );
}
