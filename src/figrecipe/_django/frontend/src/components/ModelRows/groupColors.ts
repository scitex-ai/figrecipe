/** Row groups, Chrome-style: each canvas owns a group color; its panel
 * items carry it, and the active data item carries the selected panel's
 * color. Related rows read as one group without naming text.
 */

const GROUP_COLORS = [
  "#e8a04c",
  "#6aa8ff",
  "#6fbf73",
  "#b388ff",
  "#ff7a90",
  "#4cc9c0",
];

export const groupColor = (index: number) =>
  GROUP_COLORS[index % GROUP_COLORS.length];

/** Shared by the three model rows: hovering an item lights its relatives. */
export interface RowHover {
  hoveredGroup: number | null;
  setHoveredGroup: (group: number | null) => void;
}
