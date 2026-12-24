/** Data row items: one tab per open table; the active one carries its panel's color. */

import type { CSSProperties } from "react";
import { closeDataTab, selectDataTab } from "../../store/editorNavigation";
import { useEditorStore } from "../../store/useEditorStore";
import { canvasOf } from "../../types/editor";
import type { PlacedFigure } from "../../types/editor";
import { NavigationTab } from "../NavigationTab";
import { groupColor } from "./groupColors";
import type { RowHover } from "./groupColors";
import { gettext, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

interface DataRowItemsProps extends RowHover {
  canvasKeys: string[];
  selectedFig: PlacedFigure | null;
  selectedGroupIndex: number | null;
  onShowData: () => void;
}

export function DataRowItems({
  canvasKeys,
  selectedFig,
  selectedGroupIndex,
  onShowData,
  hoveredGroup,
  setHoveredGroup,
}: DataRowItemsProps) {
  const placedFigures = useEditorStore((s) => s.placedFigures);
  const datatableTabs = useEditorStore((s) => s.datatableTabs);
  const activeTabId = useEditorStore((s) => s.activeTabId);
  const tableList = Object.values(datatableTabs);

  if (tableList.length === 0) {
    return <span className="inner-editor__tabhint">{gettext("No tables")}</span>;
  }
  return (
    <>
      {tableList.map((t) => {
        const selected = t.id === activeTabId;
        const dataPanel = placedFigures.find(panel => panel.path === t.panelPath);
        const dataGroup = dataPanel ? canvasKeys.indexOf(canvasOf(dataPanel)) : selectedGroupIndex;
        const color = dataGroup !== null && dataGroup >= 0 ? groupColor(dataGroup) : undefined;
        const grouped = color !== undefined && (t.panelPath === selectedFig?.path || hoveredGroup === dataGroup);
        return (
          <NavigationTab
            key={t.id}
            title={t.sourceRef ?? t.label}
            onRemove={() => { closeDataTab(t.id); }}
            removalDisabled={t.source === "record"}
            removeLabel={interpolate(gettext("Remove %s data tab"), [t.label])}
            type="button"
            className={`inner-editor__tabitem${selected ? " inner-editor__tabitem--active" : ""}`}
            style={grouped ? ({ borderBottomColor: color } as CSSProperties) : undefined}
            aria-current={selected || undefined}
            onMouseEnter={() => {
              if (dataGroup !== null && dataGroup >= 0) setHoveredGroup(dataGroup);
            }}
            onMouseLeave={() => setHoveredGroup(null)}
            onClick={() => {
              selectDataTab(t.id);
              onShowData();
            }}
          >
            {grouped && canvasKeys.length > 1 ? <span className="inner-editor__tabdot" aria-hidden="true" style={{ background: color }} /> : null}
            {t.label}
          </NavigationTab>
        );
      })}
    </>
  );
}
