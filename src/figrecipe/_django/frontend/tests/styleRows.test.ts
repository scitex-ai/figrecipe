/** The Details panel shows and edits the plot that was clicked.
 *
 * The answers are those of the real server: tests/figrecipe/_django/handlers/
 * test__calls.py fails when the server sends anything else.
 *
 *   node --experimental-strip-types tests/styleRows.test.ts
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  callOfElement,
  callsOf,
  pickerColor,
  styleRows,
  withOpacityOf,
} from "../src/utils/styleRows.ts";
import { NOT_KEPT, NOT_SAVED, notSavedMessage } from "../src/utils/notSaved.ts";

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
const answers = JSON.parse(read("./answers/details-panel.json"));
const calls = callsOf(answers.calls);
const element = (id: string | null) =>
  Object.keys(answers.color_map).find((key) => answers.color_map[key].call_id === id)!;

// A click on a line finds its call, and its settings are there to change.
const second = element("second");
const call = callOfElement(calls, answers.color_map, second);
assert.equal(call?.call_id, "second");
const rows = styleRows(call!, answers.color_map, second);
const row = (name: string) => rows.find((r) => r.name === name);
assert.deepEqual(row("color"), { name: "color", value: "#ff4632", type: "color", editable: true });
assert.equal(rows[0].name, "color", "the colour comes first");
assert.deepEqual(row("linewidth"), { name: "linewidth", value: 2, type: "number", editable: true });
assert.deepEqual(row("marker"), { name: "marker", value: "o", type: "text", editable: true });
assert.deepEqual(row("label"), { name: "label", value: "B", type: "text", editable: true });

// A line whose colour came from the style has a picker too.
const first = element("first");
assert.equal(
  styleRows(callOfElement(calls, answers.color_map, first)!, answers.color_map, first)[0].type,
  "color",
);

// A reference line is not another plot.
assert.equal(callOfElement(calls, answers.color_map, element(null)), undefined);
assert.equal(callOfElement(calls, answers.color_map, "ax1_title"), undefined);

// Without a recorded colour the picker starts at the colour on the canvas.
const bare = { ...call!, kwargs: {}, editable: [] };
assert.deepEqual(styleRows(bare, answers.color_map, second), [
  { name: "color", value: answers.color_map[second].original_color, type: "color", editable: true },
]);
assert.deepEqual(styleRows({ ...bare, takes_color: false }, answers.color_map, second), []);

// An answer of another shape is an error, not an empty list.
assert.throws(() => callsOf({ second: { function: "plot" } }), /no list of calls/);

// Opacity stays when a colour is chosen.
assert.equal(pickerColor("#AABBCC80"), "#aabbcc");
assert.equal(withOpacityOf("#aabbcc80", "#112233"), "#11223380");
assert.equal(withOpacityOf("none", "#112233"), "#112233");

assert.equal(notSavedMessage({ saved: true }), null);
assert.equal(notSavedMessage({ saved: false }), NOT_SAVED);
assert.equal(notSavedMessage({ saved: false, kept: false }), NOT_KEPT);
assert.equal(notSavedMessage({ saved: false, kept: true }), NOT_SAVED);

// The other sections read what the server sends for the panel.
assert.equal(answers.labels.title, "Rates");
assert.equal(answers.legend.loc, "upper left");
const legend = read("../src/components/Properties/LegendSection.tsx");
assert.ok(legend.includes(`value: "${answers.legend.loc}"`));

console.log("styleRows: ok");
