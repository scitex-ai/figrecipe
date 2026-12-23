/** A change that did not reach the recipe is told to the person in the page.
 *
 *   node --experimental-strip-types tests/notSaved.test.ts
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { NOT_SAVED, wasNotSaved } from "../src/utils/notSaved.ts";

assert.equal(wasNotSaved({ saved: false }), true);
assert.equal(wasNotSaved({ saved: true }), false);
assert.equal(wasNotSaved({}), false, "an older server does not say");
assert.equal(wasNotSaved(undefined), false);

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
for (const place of ["Properties/Properties.tsx", "DataTablePane/PlotFromColumns.tsx"]) {
  const source = read(`../src/components/${place}`);
  assert.match(source, /wasNotSaved\(answer\)\) showToast\(gettext\(NOT_SAVED\), "error"\)/, place);
}
const catalog = read("../../locale/ja/LC_MESSAGES/djangojs.po").replaceAll('"\n"', "");
assert.ok(catalog.includes(`msgid ""\n"${NOT_SAVED}"`) || catalog.includes(NOT_SAVED), "translated");

console.log("notSaved: ok");
