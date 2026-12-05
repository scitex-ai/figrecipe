/** Node test: the address bar never carries the server's absolute path.
 *
 *   node --experimental-strip-types \
 *     src/figrecipe/_django/frontend/tests/recipeUrl.test.ts
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { recipeUrlParam } from "../src/store/recipeUrl.ts";

let passed = 0;
function ok(name: string, fn: () => void) {
  fn();
  passed++;
  console.log("  ok - " + name);
}

const wd = "/app/data/users/alice/proj/first-study";

ok("a recipe inside the working directory is shown relative to it", () => {
  assert.equal(recipeUrlParam(`${wd}/figures/new_figure_001.yaml`, wd), "figures/new_figure_001.yaml");
  assert.equal(recipeUrlParam(`${wd}/a.yaml`, `${wd}/`), "a.yaml");
});

ok("a relative path, a path outside, or no working directory is kept", () => {
  assert.equal(recipeUrlParam("figures/a.yaml", wd), "figures/a.yaml");
  assert.equal(recipeUrlParam("/elsewhere/a.yaml", wd), "/elsewhere/a.yaml");
  assert.equal(recipeUrlParam(`${wd}-other/a.yaml`, wd), `${wd}-other/a.yaml`);
  assert.equal(recipeUrlParam(`${wd}/a.yaml`, null), `${wd}/a.yaml`);
});

ok("every address-bar write of ?recipe= goes through recipeUrlParam", () => {
  const here = dirname(fileURLToPath(import.meta.url));
  for (const file of ["store/figureActions.ts", "bridge/MountPoint.ts"]) {
    const source = readFileSync(join(here, "../src", file), "utf8");
    assert.equal(/params\.set\("recipe"/.test(source), false, `${file} writes recipe raw`);
    assert.match(source, /setRecipeInUrl\(/, `${file} must use setRecipeInUrl`);
  }
});

console.log(`recipeUrl: ${passed} passed`);
