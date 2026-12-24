/** Panels row items: one tab per placed panel, in its figure's group color. */

import type { CSSProperties } from "react";
import { useEditorStore } from "../../store/useEditorStore";
import { canvasOf } from "../../types/editor";
import { NavigationTab } from "../NavigationTab";
import { groupColor } from "./groupColors";
import type { RowHover } from "./groupColors";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

interface PanelRowItemsProps extends RowHover {
  canvasKeys: string[];
  onShowPanel: () => void;
}

export function PanelRowItems({
  canvasKeys,
  onShowPanel,
  hoveredGroup,
  setHoveredGroup,
}: PanelRowItemsProps) {
  const placedFigures = useEditorStore((s) => s.placedFigures);
  const selectedFigureId = useEditorStore((s) => s.selectedFigureId);
  const removeFigure = useEditorStore((s) => s.removeFigure);
  const selectFigure = useEditorStore((s) => s.selectFigure);

  if (placedFigures.length === 0) {
    return <span className="inner-editor__tabhint">{gettext("No figures yet")}</span>;
  }
  return (
    <>
      {placedFigures.map((f) => {
        const label = f.panelLetter
          ? interpolate(gettext("Panel %s"), [f.panelLetter])
          : (f.path.split("/").pop() ?? f.path);
        const selected = f.id === selectedFigureId;
        const gi = Math.max(0, canvasKeys.indexOf(canvasOf(f)));
        const related = !selected && hoveredGroup === gi;
        const lit = selected || related;
        const color = groupColor(gi);
        return (
          <NavigationTab
            key={f.id}
            onRemove={() => removeFigure(f.id)}
            removeLabel={interpolate(gettext("Remove %s from composition"), [label])}
            type="button"
            className={`inner-editor__tabitem${selected ? " inner-editor__tabitem--active" : ""}${related ? " inner-editor__tabitem--related" : ""}`}
            style={lit ? ({ borderBottomColor: color } as CSSProperties) : undefined}
            aria-current={selected || undefined}
            title={f.path}
            onMouseEnter={() => setHoveredGroup(gi)}
            onMouseLeave={() => setHoveredGroup(null)}
            onClick={() => {
              selectFigure(f.id);
              onShowPanel();
            }}
          >
            {canvasKeys.length > 1 ? <span className="inner-editor__tabdot" aria-hidden="true" style={{ background: color }} /> : null}
            {label}
          </NavigationTab>
        );
      })}
    </>
  );
}
