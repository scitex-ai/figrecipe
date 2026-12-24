/** Legend sub-panel — visibility toggle and location dropdown. */

import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import { useEditorStore } from "../../store/useEditorStore";
import { notSavedMessage, type SaveAnswer } from "../../utils/notSaved";
import { PropRow } from "./PropRow";
import { PropSection } from "./PropSection";
import { gettext, gettext_noop, interpolate } from "@scitex/sdk/ui/ts/_base/gettext.ts";

interface LegendInfo {
  has_legend: boolean;
  visible: boolean;
  loc: string;
}

const LEGEND_LOCATIONS = [
  { label: gettext_noop("Best"), value: "best" },
  { label: gettext_noop("Upper Right"), value: "upper right" },
  { label: gettext_noop("Upper Left"), value: "upper left" },
  { label: gettext_noop("Lower Left"), value: "lower left" },
  { label: gettext_noop("Lower Right"), value: "lower right" },
  { label: gettext_noop("Right"), value: "right" },
  { label: gettext_noop("Center Left"), value: "center left" },
  { label: gettext_noop("Center Right"), value: "center right" },
  { label: gettext_noop("Lower Center"), value: "lower center" },
  { label: gettext_noop("Upper Center"), value: "upper center" },
  { label: gettext_noop("Center"), value: "center" },
];

/** Where a dragged legend is; not a place to choose from the list. */
const MOVED = { label: gettext_noop("Moved by hand"), value: "custom" };

export function LegendSection({ axIndex }: { axIndex: number }) {
  const [info, setInfo] = useState<LegendInfo | null>(null);
  const { showToast, loadPreview } = useEditorStore();

  const loadInfo = useCallback(() => {
    api
      .get<LegendInfo>(`get_legend_info?ax_index=${axIndex}`)
      .then(setInfo)
      .catch(() => setInfo(null));
  }, [axIndex]);

  useEffect(loadInfo, [loadInfo]);

  const updateLegend = useCallback(
    async (updates: Record<string, unknown>) => {
      try {
        const answer = await api.post<SaveAnswer>("update_legend_position", {
          ax_index: axIndex,
          ...updates,
        });
        loadPreview();
        loadInfo();
        const message = notSavedMessage(answer);
        if (message) showToast(gettext(message), "error");
      } catch (e) {
        showToast(interpolate(gettext("Legend update failed: %s"), [e]), "error");
      }
    },
    [axIndex, loadInfo, loadPreview, showToast],
  );

  if (!info?.has_legend) return null;

  return (
    <PropSection title={gettext("Legend")} defaultOpen={false}>
      <PropRow
        label={gettext("Visible")}
        value={info.visible}
        editable
        type="checkbox"
        onChange={(v) => updateLegend({ visible: v })}
      />
      <PropRow
        label={gettext("Location")}
        value={info.loc}
        editable
        type="select"
        options={(info.loc === "custom" ? [...LEGEND_LOCATIONS, MOVED] : LEGEND_LOCATIONS).map((option) => ({ ...option, label: gettext(option.label) }))}
        onChange={(v) => v !== "custom" && updateLegend({ loc: v })}
      />
    </PropSection>
  );
}
