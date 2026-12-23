# Drawing in a separate process (plan for 0.57)

Status: a design note. Nothing here is built yet.

## Why

In a host, 0.56 draws one figure at a time inside the web process. A turn has a
waiting limit (60 s) and a working limit (30 s, `FIGRECIPE_MAX_DRAW_SECONDS`).
The working limit stops Python between two of its own steps. It cannot stop one
long call into compiled code: numpy, the Agg renderer, a font, a PDF writer. The
limits in `figrecipe._host._limits` keep such calls short by looking at sizes
beforehand. That has two weak sides:

- a limit has to be known for every setting that decides how long a call works,
  and a new matplotlib or seaborn can add one;
- memory is shared. A figure that needs too much of it hurts the whole site.

An operating system can end a process at any point and can limit its memory. So
the lasting way is to draw in a process of its own.

## Shape

    web process                          drawing process (one per open editor)
    -----------                          -------------------------------------
    request --> checks project, rights
                sends one command  ----> holds the live figure
                waits with a limit       replays, edits, draws, saves
                <---- image, boxes ----  answers with plain data

- **Commands are plain data** (JSON and bytes over a pipe): `open`, `preview`,
  `hitmap`, `edit`, `save`, `export`, `compose`, `render_spec`. No matplotlib
  object crosses the pipe, and nothing is unpickled in the web process.
- **One process per open editor**, because an editor keeps a live figure between
  requests. A pool of started processes with matplotlib already imported hides
  the start (about 1 to 2 s cold). A process that has had no request for ten minutes ends; the next
  request opens the recipe again. The recipe on disk is the state that counts.
- **Limits**: each command has a time limit, after which the process is killed
  (`SIGKILL`) and the person reads the message of 0.56. Memory is limited with
  `RLIMIT_AS` or a cgroup, processor time with `RLIMIT_CPU`. The number of
  processes for one person and for the site is limited, and requests above it
  wait in the order of arrival, as today.
- **Less to reach**: the process gets the project folder and no database
  connection, settings or secrets. It starts from a clean environment
  (`spawn`, not `fork`: the web process has threads). Where the system offers
  it, the network is closed (images by address are fetched by the web process,
  which already does this before it takes a turn).
- **Results in one step**: the drawing process writes into a scratch folder. The
  web process puts the files into the project with `replace_file`, so a killed
  process never leaves half a file.

A local editor keeps drawing in its own process, with no limits.

## What changes in the editor

| Today | Needed |
| --- | --- |
| `EditorState.fig` is a live figure in `services._editor_cache` | the cache holds a handle to a drawing process and the last answer (boxes, colour map, table names) |
| 17 handler modules reach into `editor.fig` | each becomes a command with plain arguments; the handler body moves to the drawing side almost unchanged |
| `drawing()` guards matplotlib's settings | stays on the drawing side as it is; in the web process nothing draws any more |
| `_regen_hitmap`, `_persist_recipe_snapshot` | run on the drawing side; the answer says `saved` |
| `figrecipe._rest` renders in the web process | uses the pool, one command per call, no editor |
| Undo, restore, datatable links read `editor.fig.record` | the drawing side answers with the record as plain data |
| Tests read `editor.fig` | tests of handlers go through requests; tests of drawing call the command functions directly |

Reading endpoints (files, trees, tables) stay in the web process and never wait.

`_host/_limits.py` stays, with fewer and looser limits. It gives a clear message
at once where the process limit would only say "too long".

## Order of work

1. Command functions with plain arguments and answers, still called in the web
   process. No change of behaviour. This is most of the work and can be
   released on its own.
2. The process, the pipe, limits and the pool, behind a setting.
3. Hosted editors and the REST API use it; the setting becomes the default.
4. Load test with 20 people, a figure that never ends, a figure that eats memory,
   and a kill in the middle of a save.

## Open questions

- Memory: an idle drawing process holds about 150 to 250 MB (Python, numpy, matplotlib,
  pandas, seaborn). With 30 open editors that is up to about 7 GB. A shorter idle time or
  opening the recipe again for each command (0.2 to 1 s for real recipes) are
  the alternatives; measure before choosing.
- Whether the Hub's existing job containers can run the drawing process. That
  would give cgroup limits without new machinery.
