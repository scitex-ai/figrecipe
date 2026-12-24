# FigRecipe App integration

FigRecipe owns its Django views, URLconf, workspace content and React editor.
The GUI extra declares its minimum SDK version in `pyproject.toml`. The SDK
owns `scitex_sdk.app` and `scitex_sdk.ui`; matching version strings alone do not
identify reviewed artifacts.

## Install and mount

Use a GUI extra, for example `pip install 'figrecipe[editor,app]'`, once the
coordinated SDK is available. Python plotting remains independent of Django.
The `scitex.apps` entry point declares
`figrecipe._django.apps:FigRecipeEditorConfig`; discovery retains its SDK
embedding superclass and metadata. It fails with the missing GUI-extra message
rather than substituting a plain AppConfig.

```python
INSTALLED_APPS += [
    "figrecipe._django",
    "figrecipe._django.apps.ScitexAppChatConfig",
    "scitex_sdk.ui",
]

from scitex_sdk.urls import mount_urlpatterns
urlpatterns += mount_urlpatterns("apps/figrecipe/", "figrecipe._django.urls")
```

Hosts that consume the SDK plugin companion contract read the literal
`INSTALLED_APPS_ENTRIES` tuple from `figrecipe._django`. It declares both the
editor and chat AppConfigs, so generic discovery does not require a Hub-specific
FigRecipe allowlist. Manual Django hosts still install both entries above.

The second leaf-owned registration discovers shared chat models from
`scitex_sdk.app._chat` under the existing `scitex_app` label. A host that already
owns that label must retain its single existing registration; duplicate labels
are invalid. Chat history keeps no owner, so inside a host the session endpoints
answer 501. They also need a usable database; the standalone settings keep the
dummy database and answer 501 too. Leaf startup warns when the chat registration is omitted.

The SDK mount helper preserves both `figrecipe:*` and established
`figrecipe_app:*` reverse callers at the same paths. Plain Django `include()`
does not consume the declared namespace aliases. Root editor names,
`workspace/`, and existing nested `figrecipe/<endpoint>` routes remain available.
The generic host retains its independent route-ownership and authentication
checks; these changes do not authorize a legacy Hub route cutover.

## Project authority and workspace lifecycle

Hosted mode requires an authenticated request, a `SCITEX_PROJECT_PROVIDER`,
`SCITEX_PROJECT_STORAGE` with `project_path(project_id, request)` and
`can_write(project_id, request)`, and the browser provider URL. The leaf obtains
SDK project authority before file I/O, checks path selectors beneath that root,
keeps editors separated by user/project, requires literal-true write permission
and protects mutations with CSRF. Missing authority does not fall back to cwd.

The manifest declares `figrecipe/workspace_partial.html` and
`figrecipe._django.workspace.build_workspace_context`. The generic host supplies
the trusted `stx_mount` route after building context. An explicit empty string
means the root mount; absent mount context leaves the editor unavailable.
`workspace/` renders the same content in standalone and plugin modes.

The leaf's `workspace.render_workspace_content` also renders that partial for
a generic host content endpoint. The caller supplies its resolved `stx_mount`
explicitly; `""` declares a root mount. The renderer obtains SDK project
authority before rendering and issues the CSRF cookie. Capability errors
propagate to the caller's existing response handling. A presentation-only
`current_project` never supplies filesystem authority. The full `workspace/`
page keeps its shell and remains a separate response.

Both full leaf templates extend `scitex_sdk/app/app_shell.html` and fill
`scitex_app_content`. SDK 0.3.0 supplies the adapter to its UI shell. A host can
shadow the generic adapter through its Django template directories while the
leaf retains its content, CSS and script blocks.
The legacy leaf standalone settings discover the genuine SDK App template
directory with a final filesystem loader, after project directories and
installed-app templates. A generic host must likewise discover it, either through
its single existing SDK App registration or a template-directory entry after
host overrides. Registering the SDK App core alongside the retained chat config
would duplicate their `scitex_app` label; this candidate keeps that registration
unchanged. The SDK standalone launcher already registers its App core.

`figrecipe._django.api_policy` exposes the existing read/write and editor-context
decisions, path-selector metadata, and dotted targets for the request guard and
guarded dispatcher. The leaf consumes these same declarations; specialized
path checks and request execution remain in the existing guard and dispatcher.
The metadata alone does not grant access. SDK 0.3.0 does not automatically
discover this policy export, so generic host intake must qualify its consumption
before replacing any existing host route or capability check.

The leaf subscribes to the existing `workspace:module-injected` event. Repeated
AJAX mount/unmount and project changes retire outgoing requests and reset plot,
canvas, clipboard, table, selection and undo targets while keeping display
preferences. The shared bridge checks container ownership before unmounting.
Each mount supplies its own project and API base; the global fetch function is
unchanged. A request already admitted by the server keeps its original project
authority even if the browser changes projects afterward. Resource API
resolution uses the SDK's `remember=False` option so late requests cannot
overwrite the newer navigation selection. Explicit navigation still remembers
its authorized project.

## What a figure may use in a host

`figrecipe._host._hosting.is_hosted()` decides it from the process, never from a
request: Django settings in use mean a host unless they say
`SCITEX_APP_MODE = "standalone"`. A worker process without Django settings
declares itself with `FIGRECIPE_HOSTED=1`.

In a host, figrecipe draws text with mathtext and never starts TeX. A figure
reads and writes files in its own project only. The editor declares the project
of each request. Host code that reproduces a recipe itself does the same:

```python
from figrecipe._host._project_files import project_files

with project_files(project_root):
    fig, ax = figrecipe.reproduce(project_root / "figures/plot.yaml")
```

Without a declared project, a figure reaches its own folder: a recipe that is
opened reads the files beside it, and a program that saves a figure (`fr.save`,
`fig.savefig`, `fig.save_recipe`) writes beside the name it chose. Nothing is
written through a link. A thread starts without a project: declare it inside the
thread. Host code that uses matplotlib in the same process takes a turn with
`figrecipe._host._turn.drawing()`, because matplotlib's settings belong to the
process.

A turn waits for up to 60 seconds and works for up to 30. The second limit is
the host's to choose: `FIGRECIPE_MAX_DRAW_SECONDS`, a Django setting or, without
Django settings, an environment variable; 0 means none. A figure at its limit is
stopped, its figures are closed, the settings are put back, and
`figrecipe._host._turn.HostTookTooLong` says so. Python stops between two of its
own steps, so one long call into numpy or the renderer ends first. The sizes in
`figrecipe._host._limits` keep such calls short. The
[plan for 0.57](drawing-in-a-separate-process.md) is to draw in a process that
can be ended at any point.

A setting, size or file that is not offered raises `figrecipe._host._hosting.HostRefusal`,
whose text is written for the person who made the figure.

## Frontend and static assets

The frontend imports the SDK's public `@scitex/sdk/ui/...` exports, including the
React bridge and shared CSS. For the installed SDK, run `python configure.py`,
then normal `npm install`, `npm run build`, and `npm run build:lib` in
`src/figrecipe/_django/frontend`. The committed dependency supports the exact
pinned SDK source checkout in CI. Both builds preserve strict TypeScript and
React peer deduplication. Templates extend `scitex_sdk/app/app_shell.html`;
compiled leaf assets remain under `figrecipe/`.

## Current feature and rollout limits

Plot, Data and Canvas are available in both modes. Canvas Save writes the
existing `composed.png` into the authorized project. Loading a recipe reproduces
that recipe; PNG save does not persist an editable composition or canvas layout.
Hosted ZIP remains explicit 501 until scoped extraction is implemented. The
standalone retains local directory selection, ZIP recipes and local terminal;
hosted terminal transport is host-owned.

The retained legacy Hub bridge, its model/migration ownership, full chat/store
parity, jobs/collaboration, editable composition persistence and production
source/build identity remain separate rollout gates. Synthetic local SQLite
chat testing establishes local ORM compatibility, not tenant store isolation.
No existing Hub domain route is removed by this leaf package candidate.

See [shared SDK ownership](scitex-app-and-ui.md) for dependency and packaging
contracts.
