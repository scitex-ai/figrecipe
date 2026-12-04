/** Node test for the project-recipe entries the empty editor offers.
 *
 *   node --experimental-strip-types \
 *     src/figrecipe/_django/frontend/tests/projectRecipes.test.ts
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { projectRecipeEntries } from "../src/components/ProjectRecipes/projectRecipes.ts";
import type { FileTreeItem } from "../src/types/editor.ts";

let passed = 0;
function ok(name: string, fn: () => void) {
  fn();
  passed++;
  console.log("  ok - " + name);
}

// The shape api/files returns for a project created from a template.
const templateTree: FileTreeItem[] = [
  {
    name: "figures",
    path: "figures",
    type: "directory",
    children: [
      {
        name: "sample_plot.yaml",
        path: "figures/sample_plot.yaml",
        type: "file",
        has_image: true,
        is_current: false,
      },
    ],
  },
];

ok("a recipe nested in figures/ is offered with its project path", () => {
  assert.deepEqual(projectRecipeEntries(templateTree), [
    { path: "figures/sample_plot.yaml", label: "sample_plot.yaml", hasImage: true },
  ]);
});

ok("nested directories are walked in the server's order", () => {
  const tree: FileTreeItem[] = [
    { name: "b.yml", path: "b.yml", type: "file" },
    {
      name: "scripts",
      path: "scripts",
      type: "directory",
      children: [
        {
          name: "out",
          path: "scripts/out",
          type: "directory",
          children: [{ name: "c.yaml", path: "scripts/out/c.yaml", type: "file" }],
        },
      ],
    },
  ];
  assert.deepEqual(
    projectRecipeEntries(tree).map((e) => e.path),
    ["b.yml", "scripts/out/c.yaml"],
  );
});

ok("an empty or missing tree yields no entries", () => {
  assert.deepEqual(projectRecipeEntries([]), []);
  assert.deepEqual(projectRecipeEntries(undefined), []);
  assert.deepEqual(projectRecipeEntries(null), []);
});

ok("non-yaml leaves are never offered as recipes", () => {
  const tree: FileTreeItem[] = [{ name: "a.png", path: "a.png", type: "file" }];
  assert.deepEqual(projectRecipeEntries(tree), []);
});

// Source conformance: every "No figures yet" empty state that can be seen
// with an empty canvas offers the project's recipes instead of dead-ending.
const here = dirname(fileURLToPath(import.meta.url));
const SRC = join(here, "..", "src");
for (const file of [
  "components/ModelRows/FigureRowItems.tsx",
  "components/CanvasPane/CanvasPane.tsx",
  "components/Gallery/GalleryStart.tsx",
]) {
  ok(`${file} offers the project's recipes in its empty state`, () => {
    const text = readFileSync(join(SRC, file), "utf8");
    assert.match(text, /<ProjectRecipeList\b/);
  });
}

console.log(`\n${passed} passed`);
