/** The Style section of the Details panel: which plot, which settings.
 *
 * Kept free of React and of the store, so that a test can feed it the answers
 * a real server gave (tests/answers/details-panel.json).
 */

import type { CallRecord } from "../types/editor";

export interface StyleRow {
  name: string;
  value: string | number | boolean;
  type: "color" | "number" | "checkbox" | "text";
  editable: boolean;
}

/** The recorded calls in an answer of `calls?ax_index=N`. */
export function callsOf(answer: unknown): CallRecord[] {
  const calls = (answer as { calls?: unknown } | null)?.calls;
  if (!Array.isArray(calls)) throw new TypeError("the answer has no list of calls");
  return calls as CallRecord[];
}

type ColorMap = Record<string, unknown> | null | undefined;

function entryOf(colorMap: ColorMap, element: string | null) {
  return (element ? colorMap?.[element] : undefined) as
    | { call_id?: string | null; original_color?: string }
    | undefined;
}

/** The plot an element belongs to; none for a title or a reference line. */
export function callOfElement(
  calls: CallRecord[],
  colorMap: ColorMap,
  element: string | null,
): CallRecord | undefined {
  const id = entryOf(colorMap, element)?.call_id;
  return id ? calls.find((call) => call.call_id === id) : undefined;
}

const HEX = /^#[0-9a-f]{6}([0-9a-f]{2})?$/i;

export function pickerColor(value: string): string {
  return HEX.test(value) ? value.slice(0, 7).toLowerCase() : "#000000";
}

/** The chosen colour, as see-through as the one it replaces. */
export function withOpacityOf(before: string, chosen: string): string {
  return HEX.test(before) ? chosen + before.slice(7) : chosen;
}

function rowType(name: string, value: string | number | boolean): StyleRow["type"] {
  if (typeof value === "number") return "number";
  if (typeof value === "boolean") return "checkbox";
  return (name === "c" || name.includes("color")) && HEX.test(value) ? "color" : "text";
}

/** One row per single value. A plot that takes one colour always has a picker:
 *  without a recorded colour it starts at the colour on the canvas. */
export function styleRows(
  call: CallRecord,
  colorMap: ColorMap,
  element: string | null,
): StyleRow[] {
  const editable = new Set(call.editable ?? []);
  const rows: StyleRow[] = [];
  for (const [name, value] of Object.entries(call.kwargs)) {
    if (typeof value !== "string" && typeof value !== "number" && typeof value !== "boolean") continue;
    rows.push({ name, value, type: rowType(name, value), editable: editable.has(name) });
  }
  const drawn = entryOf(colorMap, element)?.original_color;
  if (call.takes_color && drawn && !rows.some((row) => row.name === "color"))
    rows.push({ name: "color", value: drawn, type: "color", editable: true });
  return rows.sort((a, b) => Number(b.type === "color") - Number(a.type === "color"));
}
