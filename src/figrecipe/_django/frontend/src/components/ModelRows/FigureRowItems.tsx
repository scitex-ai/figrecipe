/** Figures row items: one tab per canvas ("Figure N", paper-style).
 *
 * With an empty canvas the row offers the project's own recipes (opening
 * one lands on the Figure canvas) and reads "No figures yet" only when the
 * project truly has none.
 */

import type { CSSProperties } from "react";
import { useEditorStore } from "../../store/useEditorStore";
import { canvasOf } from "../../types/editor";
import type { PlacedFigure } from "../../types/editor";
import { NavigationTab } from "../NavigationTab";
import { ProjectRecipeList } from "../ProjectRecipes/ProjectRecipeList";
import { groupColor } from "./groupColors";
import type { RowHover } from "./groupColors";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

interface FigureRowItemsProps extends RowHover {
  canvasKeys: string[];
  selectedFig: PlacedFigure | null;
  onShowCanvas: () => void;
}

export function FigureRowItems({
  canvasKeys,
  selectedFig,
  onShowCanvas,
  hoveredGroup,
  setHoveredGroup,
}: FigureRowItemsProps) {
  const placedFigures = useEditorStore((s) => s.placedFigures);
  const removeFigure = useEditorStore((s) => s.removeFigure);
  const selectFigure = useEditorStore((s) => s.selectFigure);

  if (canvasKeys.length === 0) {
    return (
      <ProjectRecipeList
        variant="row"
        onOpen={onShowCanvas}
        fallback={<span className="inner-editor__tabhint">{gettext("No figures yet")}</span>}
      />
    );
  }
  return (
    <>
      {canvasKeys.map((key, i) => {
        const first = placedFigures.find((f) => canvasOf(f) === key);
        const selected = !!selectedFig && canvasOf(selectedFig) === key;
        const related = !selected && hoveredGroup === i;
        const lit = selected || related;
        const color = groupColor(i);
        const base = key.split("/").pop() ?? key;
        const tracked = placedFigures.some(
          (f) => canvasOf(f) === key && f.clewTracked,
        );
        return (
          <NavigationTab
            key={key}
            onRemove={() => removeFigure(placedFigures.filter(f => canvasOf(f) === key).map(f => f.id))}
            removeLabel={interpolate(gettext("Remove Figure %s from composition"), [String(i + 1)])}
            type="button"
            className={`inner-editor__tabitem${selected ? " inner-editor__tabitem--active" : ""}${related ? " inner-editor__tabitem--related" : ""}`}
            style={lit ? ({ borderBottomColor: color } as CSSProperties) : undefined}
            aria-current={selected || undefined}
            title={base}
            onMouseEnter={() => setHoveredGroup(i)}
            onMouseLeave={() => setHoveredGroup(null)}
            onClick={() => {
              if (first) selectFigure(first.id);
              onShowCanvas();
            }}
          >
            {canvasKeys.length > 1 ? <span className="inner-editor__tabdot" aria-hidden="true" style={{ background: color }} /> : null}
            {interpolate(gettext("Figure %s"), [String(i + 1)])}
            {tracked ? (
              <span
                className="inner-editor__tracked"
                title={gettext("Tracked by clew")}
                aria-label={gettext("Tracked by clew")}
              >
                <i className="fas fa-link" aria-hidden="true" />
              </span>
            ) : null}
          </NavigationTab>
        );
      })}
    </>
  );
}
