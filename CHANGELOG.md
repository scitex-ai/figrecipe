# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.58.3] - 2027-01-02

### Changed

- Django settings tests use an example host name and a documentation-only IP
  address when checking how the editor reads its allowed hosts.

### Fixed

- A figure saved with `stx.io.save` in a recorded session no longer leaves the
  paths of its temporary staging folder in the record. scitex-clew reported them
  as missing files.

## [0.58.2] - 2027-01-02

### Added

- Combine saved figures into editable panels using their recipes or their image,
  PDF, or EPS exports.
- View recipe details without loading the data. The Quick Start shows how to
  export a plotted series to CSV.

### Fixed

- Redrawn figures keep the grid in front of or behind the plotted data as set with `set_axisbelow()`.
- Editor pages load their files locally and work without an internet connection.
- Redrawn figures keep the legend font. Size edits in the recipe now apply to
  axis labels, tick labels, legends, and default scatter points.
- The save check reports legend font changes and distinguishes exact pixel
  matches from small differences. A redraw with a different width or height fails
  validation even when the overlapping pixels match.
- Crop margins keep transparent and partially transparent backgrounds. Redraws
  and ZIP previews also keep the saved background and export resolution.
- Redraws keep shared labels, panel label positions, colorbars, separate legends,
  and settings for math and vector fonts. Shared labels stay clear of the plots in
  combined PNG, PDF, and SVG figures.
- Redrawing and exporting preserve named table columns, timezones, uncertainty
  bounds, histogram weights and bins, and data stored inside ZIP recipes.
- Combined figures keep repeated panels and their credits. Export refuses to
  overwrite source images or recipe data. The same base filename can be used for
  redraws in different image formats while keeping links to the source data.
- Heatmap labels stay readable over transparent cells, confusion matrices show
  fractional values, and boxplot styles affect only their own plots.
- Plot specifications check panel positions and p-values, read single-array NPZ
  files and nearby CSVs, keep coordinates of zero, and read both limits of a band
  from CSV. They warn when a second axis cannot be redrawn and protect input files.
- The command line names missing plot data and unsupported output formats. Plot
  and redraw accept equivalent JPEG and TIFF extensions. With `--show`, redraw
  writes the requested file before showing the preview.
- Python and command-line inspection and data export accept images with recipes
  beside them, plus plain or zipped recipe folders. In hosted Python programs,
  relative paths work for redraw, validation, inspection, and data export. Export
  also finds CSVs beside the target of a recipe link within the project.
- Python validation rejects negative or non-finite error thresholds up front.

### Changed

- Require scitex-io 0.16.4 or newer on Python 3.11 and newer.

## [0.58.1] - 2026-12-31

### Fixed

- Source distributions omit the documentation tree so they unpack without symbolic links.
- The README Quick Start and gallery commands run on a standalone FigRecipe installation.
  The diagram previews match the documented commands, and the gallery runner leaves
  previous outputs intact by using a fresh run directory.
- Replayed diagrams preserve their typography and bundled icons. Composed figures keep
  their saved axis limits and place captions above the plot titles.
- The CLI reports unequal image sizes and invalid comparison thresholds. Hitmaps use the
  documented colors and refuse output paths that would overwrite an input image.

- **`save_html`: the value between two points is that of the drawn line on a log axis too**, and
  on symlog and function scales. The page joined the values of the points instead of their places:
  half way between 10 and 10000 on a log axis it showed 5005, where the line stands at 316 (#680).
  At the points themselves, and on linear axes, the values were right. Where the line has left the
  axes there is no marker. Save the page again to repair it.
- `save_html`: the value box and the numbers of a zoomed axis are sans serif, as the figure.

## [0.58.0] - 2026-12-25

**Stars and p values in existing figures can be wrong: until 0.57.2 they could be drawn from the
p value before the correction for several comparisons, so that a difference looks more significant
than it is.** Affected are figures made with 0.8.1 to 0.57.2 from post-hoc or corrected results
(Tukey, Games-Howell, Dunn, Dunnett, Holm, Bonferroni, FDR, Sidak). Run the script of the figure
again with this version and compare the text: a saved recipe keeps the old stars.

### Changed

- Adding an image by its web address uses `scitex_web.public_fetch` (scitex-web, part of the
  extras `editor`, `app` and `desktop`). The rules are the same: public addresses only, and
  limits for the size and the time.
- The changes of composed figures that 0.57.1 announced for 0.58.0 are not in this version. The
  warnings now name 0.59.0.

### Fixed

- **Marks of post-hoc and corrected results show the ADJUSTED p value.** `annotate_from_stats`
  and `from_scitex_stats` read `p_value`, which in a result of `scitex_stats.posthoc_test` is the
  p value before the correction for several comparisons (for example "*" for 0.016, where the
  adjusted value is 0.071 and the test does not reject). In a result of `scitex_stats.correct`
  the stars of the single test were drawn. **Affected is every figure made in 0.8.1 to 0.57.2
  with one of these functions, or with `scitex_stats.annotate`, from such a result; with
  `stats_results` of the MCP plot tools in 0.26.0 to 0.57.2; and with `StatResult.from_mapping`
  in 0.32.0 to 0.57.2.** Results of a single test are not affected. The first value found is now
  shown of `pvalue_adjusted`, `p_adjusted`, `p_adj`, the names of other packages (`padj`,
  `p-corr`, `p_holm`, `pvals_corrected`, `q_value`, ...), `pvalue` and `p_value`. No star is drawn
  where the result says that the test does not reject, and stars in a result are drawn only if
  they agree.
- The mark of a comparison looks the same whether or not the result brings stars. "Not
  significant" is always written "n.s."; it was "ns" where the result, or `from_scitex_stats`,
  said so. Stars are always in the weight of the style (bold in SCITEX); those of a result were
  drawn in normal weight. The `stars` of a converted result still say "ns".
- **An adjusted p value that is not a number (NaN, None) gives no mark, with a warning that says
  so.** The p value before the correction is never shown in its place. `StatResult.from_mapping`
  and `stats_results` of the MCP plot tools refuse such a result. Plain p values are drawn as they
  are given: figrecipe corrects nothing for the number of comparisons.
- **`stx_mean_ci` (`fr_mean_ci`) and `mean_ci_line` draw the confidence interval of the mean:
  the default picture changes.** The band labelled "CI=95%" was the range of the samples from
  percentile 2.5 to 97.5; it is now `mean ± t · SD / √n`, and the label says "95% CI of the
  mean". **Affected is every figure made with `stx_mean_ci` in 0.26.0 to 0.57.2 or with
  `mean_ci_line` in 0.16.1 to 0.57.2, at any level:** the band was too narrow on average with
  up to 5 samples (0.4 of the right width with 3) and too wide with more (2 times with 10,
  5 times with 30, 20 times with 400). The line of the mean was right. `fr.reproduce` of an old
  `stx_mean_ci` recipe draws the corrected band. A single sample has no band and the label
  says "no CI". **The levels 0 and 100 are now refused**, because they are no levels of a
  confidence interval; an old recipe with one of them is still drawn as it was saved (with 100
  the range of the samples), with a warning and a label that says so. `mean_ci_line` leaves out
  missing values, as `stx_mean_ci` does.
- **`annotate_from_stats` puts each mark over its own groups: the default places change.**
  Without `positions` every comparison was drawn between x = 0 and x = 1, so "A vs C" stood over
  A and B. **Affected is every mark drawn in 0.8.1 to 0.57.2 without `positions` and without
  `x1` and `x2` in the comparison, except a mark between the groups that stand at 0 and 1. Run
  the script again: a saved recipe holds the wrong places.** The groups are now found by the tick
  labels of the x axis; without such labels they are 0, 1, 2, ... in order of appearance, with a
  warning. A comparison without a known place is not drawn, with a warning (with `positions` it
  was left out silently). `from_scitex_stats` now keeps `groups`, `x1` and `x2`. The two groups
  are also read from the post-hoc and two-sample results of scitex-stats (`group1` and `group2`,
  `group_i` and `group_j`, `treatment` and `control`, ...).
- **`stats_results` of the MCP plot tools: each mark stands over its own groups.** The results
  were placed by counting, the second one over the second and third group, whatever it compared.
  **Affected is every figure made with `stats_results` in 0.26.0 to 0.57.2 without `x1` and
  `x2`; make it again.** The groups are now found by the x labels. If they are not there, or if
  one of several results names no groups, the tool refuses with a message.
- `ax.boxplot(..., labels=[...])` and the MCP tool `plt_boxplot` with `labels` work again with
  matplotlib 3.10 and later. The version was compared as text, where 3.10 comes before 3.9; from
  matplotlib 3.11 on the call was an error.
- `from_scitex_stats` keeps every comparison of a result. It kept only the first, without a
  message. It also takes the tables of `posthoc_tukey`, `posthoc_games_howell` and
  `posthoc_dunnett`, and `pvalue` as well as `p_value`. A result without a p value is named in a
  warning; it was left out, or drawn as an empty bracket, without a message.
- `load_stats_bundle` works with the current scitex-stats: it called a function that no longer
  exists there. It warns of a result with p = 1.0 and a statistic of 0, which older versions of
  scitex-stats saved for a result that they could not read.
- **`fr.compose(..., panel_labels=True)` prints the letters of the layout: some default letters
  change.** A tiled layout prints its own names when they are single letters (`[["B", "A"]]` was
  lettered A, B); panels placed in mm are counted in reading order, not in the order of
  `sources`; an empty grid cell no longer uses up a letter. The same letters stand in front of
  the panel captions, in the figure and in the `.tex` file, and of the data files of a grid
  (`B_plot_000_x.csv`). Captions given by hand stay with their panel and take its new letter.
  **Affected are composed figures made with 0.19.0 to 0.57.2 where the names, the order of
  `sources` or an empty cell differ from A, B, C in reading order: compare their letters with
  the text.** An old recipe keeps its old letters; run the script again.
- **Arrows of a diagram reach their boxes when the gap is small.** An arrow between boxes in
  neighbouring rows, 1 to 6 mm apart and not above each other (or in neighbouring columns), ran
  almost level between the two and touched neither; below 4 mm its ends had passed each other.
  Each end now stays within a quarter of the gap from its box. **Affected are diagrams drawn
  with 0.47.2 to 0.57.2.** Arrows across a gap of 8 mm or more are drawn as before with the
  default `margin_mm`; short straight arrows change by up to 1 mm.
- `axhspan` and `axvspan` keep their own edge when a figure is saved. With matplotlib 3.9 and
  later they got the black outline of a bar, also with `lw=0`.
- `distribute_panels(direction="vertical", spacing_mm=...)` keeps the rows in their order. It
  stacked them upwards from the top row, so the second and third rows were put above the
  first, partly outside the figure. Rows are now stacked downwards from the upper edge of
  the first row, with the asked space between them.

### Removed

- An internal module that could never be imported
  (`_scitex_compat/_csv_formatters/_export_as_csv.py`).

## [0.57.2] - 2026-12-25

### Fixed

- **`save_html` shows the right values at the pointer.** For a figure that had not been
  drawn before, the page read the axes before matplotlib had set their limits, and showed
  values between 0 and 1 without a warning. **Please write again every page that
  `save_html` or `html_fragment` made with 0.57.0 or 0.57.1 from a figure that was not
  saved or drawn before in the same script.** Pages written after `savefig` or `fr.save`
  were right.

## [0.57.1] - 2026-12-25

No picture changes in this version. 0.58.0 will change composed figures; the warnings
below name what it concerns.

### Added

- `fr.compose` with a grid warns about `space_*_mm`, `margin_*_mm` and
  `constrained_layout`, which 0.58.0 refuses, and about `gap_mm`, `canvas_size_mm` and
  `width_mm`, which have no effect on a grid until then. A style file with sections
  figrecipe does not know is announced in the same way.

### Changed

- CI: the editor tests in a browser run on GitHub's own machines when the organization
  variable `CI_CHECKS_RUNS_ON` says so. Releases stay on our runners.

### Fixed

- **`figrecipe compose` works.** It failed for every input. It now places recipes,
  images and bundle folders at the size they were saved with.
- **`plt_compose` takes positions.** The dict form with `xy_mm` and `size_mm` was refused.
- **An ignored size is announced.** `fr.subplots()` warns when `figsize` or the loaded
  style (MATPLOTLIB) makes it ignore sizes in mm, and `fr.reproduce_bundle()` warns
  when it draws several axes into one.
- **The skill pages, the command reference and the help texts match the code**: sizes
  in mm (of the axes, not of the page), what composition does to them, style
  unloading, commands, options and names of MCP tools. A test compares commands and
  tool names on the pages with the code.
- The Save button of the editor reads "Saved" until the figure changes. It said so for
  two seconds only. The message about it stands higher, where nothing covers it, stays
  longer, and is no longer taken away by an earlier one.
- The details of a title or of an axis name no longer read "Loading element details…"
  without end. Such an element has none. Details that could not be read say why.
- One figure alone has no coloured dot in the lists of figures, panels and data. The dot
  tells several figures apart, and a single one looked like "not saved".
- Saving a figure whose axis names an older version had cut repairs its recipe too, not
  only the picture beside it.

## [0.57.0] - 2026-12-25

### Added

- **The program writes where the numbers come from.** The MCP plot tools look up
  the origin recorded beside a project file (`scitex_sdk.origins`) and write it
  under the figure: for `data_file` without being asked, for inline numbers when
  the new `source_files` names the files. The result's `sources` says what was
  written, or that a file has no recorded origin; nothing is made up. The recipe
  keeps the files and the line, and `plt_compose` writes the sources of all its
  panels once.
- **Your own editor themes.** A YAML file under `<project>/.scitex/figrecipe/styles/`
  is offered in the editor's **Theme** menu and needs only the settings that differ
  from the SCITEX preset. The standalone editor also lists the styles under
  `$SCITEX_DIR/figrecipe/styles/`. In a host a theme file follows the same rules as
  every other file of a project.
- **`figrecipe.io.save_html(fig, path)`** writes one interactive page that needs no
  network: values at the pointer, a box to zoom, a double click to go back.
  `figrecipe.io.html_fragment(path)` gives the part to put into another page.

### Changed

- Needs `scitex-sdk` 0.5.36, the first version with `scitex_sdk.origins`.
- A panel with a caption keeps its size in a composed figure: the space below it
  is no longer reserved for a caption that compose does not draw there. The
  recipe records it as `figure.panel_bbox`.
- Require `scitex-config>=0.4.2`. In 0.4.2, `get_scitex_dir()` no longer
  falls back to `SCITEX_DIR` from a `.env` file, so no part of the stack reads
  `.env`.
- The command line says that it ignores `FIGRECIPE_CONFIG`, and a warning names a
  runtime folder of an older version that is no longer read.
- Graph and diagram SVGs are made without painting the whole canvas first, which took
  about half of the time for large graphs. The result is the same.
- `ax.pie` writes percentages only when you pass `autopct`, as matplotlib does. The
  SCITEX style had added them to every pie.
- Running figrecipe's own tests no longer writes a file into the site-packages of the
  environment. Coverage of subprocesses is set in `pyproject.toml`.
- **A pushed version tag publishes.** Pushing a `v*` tag whose commit is on `main` and
  whose version matches `pyproject.toml` runs the tests, builds, publishes to PyPI and
  creates the GitHub release, with no manual dispatch. `workflow_dispatch` from `main`
  stays as a way to run it again for an existing tag.
- **A figure from the API has the size it was asked for.** `figure.width_mm` and
  `height_mm` were the size of the axes, so 80 x 60 mm came back as 93 x 76 mm. Now they
  are the size of the image, and the axes get what the names, ticks and caption leave.
  Nothing is scaled. The answer also names the size of the axes. A size with no room for
  the axes is refused. `render_spec_to_bytes` does the same with `whole_page=True`, and
  the plot tools keep the size of the axes.
- The description of the API names `xlabel`, `ylabel` and `title` instead of "labels".
- **A replayed recipe keeps to the look of the figure.** It sets fonts, sizes, colours,
  lines, ticks, grid, legend and layout. A recipe that draws its text with LaTeX is opened
  with `fr.reproduce(..., allow_tex=True)` or inside `with fr.allow_tex():`
  (`figrecipe reproduce --allow-tex`, or `FIGRECIPE_ALLOW_TEX=1` for the editor). Scripts
  that use LaTeX themselves work as before.
- A host draws with figrecipe and matplotlib alone. Graphs are laid out by figrecipe there.
  `FIGRECIPE_PROGRAMS=dot` lets a host use Graphviz.
- **A diagram is sent to a website only when you name it.** Without an installed Mermaid or
  Graphviz, `backend="auto"` sent the text of the diagram to mermaid.ink. It says now what
  to install. `backend="mermaid.ink"` still uses the website.

### Fixed

- A figure opened in the editor stands as it was made. A style that other code
  had loaded in the same process moved its axes over the whole picture, and its
  title and labels lay outside.
- Choosing a theme in the editor no longer moves the axes of the figure.
- The `caption` of a declarative spec is kept in the recipe. It was missing from
  the figure drawn again.
- `plt_compose` draws its `caption`, which it had ignored.
- **A composed figure keeps shared scales.** Axes made with `sharex` or
  `sharey` were each scaled to their own data once `compose` placed them by
  millimetres. With the inner tick labels hidden, two different scales then
  stood under one set of numbers, without a warning. `compose` now links such
  axes again, and the saved recipe records the link (`compose_share`).
- **A title at the left or the right takes the font, size and colour of the style.**
  Only the centred title did, so Japanese text in the others could be drawn as
  empty boxes.
- R10 reported an icon placed in a box title's intentional blank line (a title like `"\nTitle"` with an icon above it via `add_icon`) as overlapping the text. The icon-overlap test now uses the extent of the title's non-blank lines; text lines are never trimmed, so a real overlap is still reported.
- Figures that differed from the figure their recipe gives, so that `fr.save` refused
  them, are kept in full: `ax.set(...)` with ticks, labels or limits, `violinplot` with
  `positions` or `showmeans`, the baseline colour of `stem`, `sns.stripplot` with its
  random jitter, error bars that seaborn resamples (they use seed 0 unless you give one),
  and the "1e6" beside an axis in the first figure of a process.
- `sns.heatmap` and other seaborn plots of a whole table keep the table in the recipe.
  Only a note that there had been one was kept, so the figure could not be drawn again.
- **A panel's own colorbar keeps its place in a composed figure.** The colorbar that
  `stx_conf_mat` or `sns.heatmap` draws stood elsewhere, with other ticks, when the
  composed figure was drawn again, and `fr.save` refused the figure.
- The editor works in its folder also where `SCITEX_API_TOKEN` is set. The SDK then took
  the folder for the name of an app and asked the cloud for its files.
- `fr.reproduce` draws a recipe with the font sizes and the font chosen in the editor.
  A size recorded with a title or a label had won over them.
- A figure that grew in the editor by further plots keeps its size and the places of
  its panels when it is opened again. They had been squeezed into the first size.
- The lint rule STX-P009 no longer flags `lw="signal"`, which asks the style for its
  width instead of overriding it.
- A function given as `autopct` is kept in the recipe as the labels it wrote, and the
  figure drawn again shows the same ones.
- A long or Japanese caption is broken into lines that fit the figure. It had been
  wrapped by a number of letters and could make the image several times too wide.
- `fr.save` takes `caption=`, as the lint message STX-FM019 has said.
- `figrecipe --json <command>` answers with JSON for every command that has a `--json`
  option. Several, `diff` among them, printed text.
- `figrecipe crop` with a bad margin and `gui` with a port outside 1-65535 say so
  instead of failing with a traceback, and an unknown style name is an error.
- `Diagram.save` reports a layout that failed its rules for SVG and PDF too, gives a path
  without a suffix the one of the file it writes, and writes the hitmap as PNG beside
  any format.
- Opening a figure that already stands on the canvas selects it instead of placing the
  same file a second time.
- **The names of both axes are on the page of a figure made in the editor.** The page was
  made for the empty axes, so a name that came with the first plot was cut. The page grows
  by what is missing. The axes keep their size.
- A new figure has no title until somebody writes one. It carried "New Figure".
- Save writes one picture for a figure of one panel. It also wrote `composed.png`, so the
  figure stood twice in the list of a paper. Several panels are still composed, and a
  second figure no longer writes over the first one.
- The picture beside a recipe has a white page. Its black text was lost on a dark one.
- The button that takes back the changes of the look works again, and is called "Reset
  look". In Japanese it had the same words as Undo.
- The API refuses a figure spec that draws nothing, and says what a spec needs. An empty
  `{}` came back as an empty picture and a success.
- The lint rules STX-I001, I009, P001, P002, P003 and P005 were skipped without a word where
  the umbrella package `scitex` is not installed. They need figrecipe only, and so do FM010
  and FM011, which said otherwise. I001 and I009 name figrecipe besides `stx.plt`.

## [0.56.4] - 2026-12-24

### Changed

- When a change in the editor cannot be saved, the message says so without guessing at
  the reason, and it can be read inside a host: it lay behind the host's header.
- Needs `scitex-sdk` 0.5.35.

### Fixed

- The editor's title field shows a title that stands at the left or the right.
  It was empty for such a chart, as if the chart had no title.
- `plt_barh` draws the labels as labels and the widths as lengths. It had them the
  wrong way round: a table of months and counts became bars as long as "4月".
- Bars whose length is text are refused, with what to do. The names of two columns
  without `data_file` were drawn as one bar of height 1, without a warning.
- A figure whose recipe carries its own data (`data_format="inline"`) can be changed
  and saved again. Writing the recipe failed, and the editor said so only in the
  server's log: the change was visible until the server started anew, then it was gone.
- `extract_data` returns the numbers of every kind of plot. Horizontal bars and all
  plots outside a short list gave an empty result without a word, and a recipe that
  carries its own data gave the placeholder `__FILE__` in place of its numbers.
- `loglog` and `semilogx` with names or dates as x say that a logarithmic axis needs
  numbers. They saved an empty chart without a word. Numbers written as text are read.
- The editor notices when its recipe was written by somebody else (another session, an
  app, the AI) and reads it anew. It kept its own copy for up to an hour and put the old
  figure back with the next change.
- Adding a template a second time no longer writes over the figure made from the first
  one: a changed figure stays, and the new copy gets a name of its own.
- A link that names a figure opens the editor on that figure, also on the first visit.
  It opened on the data table.

## [0.56.3] - 2026-12-24

### Fixed

- On Python 3.13 a figure whose working time ends at the very moment it is finished
  no longer keeps the turn: the watch does the clean-up that was passed by, so the
  next figure is drawn within a moment. Python 3.11 and 3.12 were not affected.

### Changed

- The release tests use the organization's number of workers instead of every core
  of the machine.

## [0.56.2] - 2026-12-24 [not published]

Please do not use 0.56.1: it loses the data of figures saved with
`data_format="inline"`.

### Fixed

- A figure saved with `data_format="inline"` keeps its data. 0.56.1 dropped it when
  the recipe was opened, so the figure came back empty and `fr.save` failed.
- A program of a host (a Django site) saves its own figures again without naming a
  project first; the save reaches the folder it writes to and nothing else.

## [0.56.1] - 2026-12-24

The first published version of 0.56.

### Fixed

- A figure whose working time ends at the very moment it is finished can no longer
  keep the turn: the stop waits while a `with` block is entered or left.

## [0.56.0] - 2026-12-24 [not published]

A host is a Django site that mounts the editor or the REST API for several
people. The local editor you start yourself is not one.

### Changed for hosts

- **Text is drawn with mathtext.** A recipe, style, override, spec or bundle
  that sets `text.usetex`, `text.latex.*`, `pgf.*` or `usetex` is answered with
  a message that says which setting to remove. `$x^2$` and other mathtext work
  as before. Fonts are named by family, not by file.
- **A project's figures use that project's files.** Data files, icon images,
  overrides, styles and bundles are opened, and figures are saved, inside the
  project of the request. Host code that opens or saves figures itself, also in
  a thread it starts, names the folder with
  `figrecipe._host._project_files.project_files(folder)`; a worker process
  without Django settings sets `FIGRECIPE_HOSTED=1`. See
  `docs/SCITEX_APP_INTEGRATION.md`.
- **Figures are drawn one after the other**, in the order of the requests, and
  matplotlib's settings return to what they were after each one. Lists, tables
  and files do not wait. A request that waits longer than a minute is answered
  with 503.
- **Pictures have a size limit.** A drawing has up to 75 million pixels and a
  composed canvas up to 40 million (A3 at 300 dpi has 17 million). Larger ones
  are answered with a message; SVG and PDF downloads are not limited by the
  page size.
- **One figure works for up to 30 seconds** (`FIGRECIPE_MAX_DRAW_SECONDS`, a
  Django setting or an environment variable). A figure that takes longer is
  stopped with a message, and the next person draws. One long call into compiled
  code ends first; the limits below keep such calls short.
- **A figure has a size limit in other ways too**: 400 panels, 20,000 plotting
  calls, 20 million values, 1 MB for a recipe and 100 MB for one data file. The
  settings that decide how long a drawing takes, such as bins, contour levels,
  image filters, fonts, markers and line widths, have a range each. Data,
  positions, axis limits and dates have none. A number written as a text counts as
  that number. A format writes a number at most 100 signs wide, and one text has
  up to 20,000 letters. The message names the setting, its value and the range.
- **Linear algebra uses one core while a host draws**, when `threadpoolctl` is
  installed. Otherwise set `OPENBLAS_NUM_THREADS=1` for the process.
- **Chat history is a local feature.** The session endpoints answer 501.

### Changed everywhere

- **A recipe sets how its figure looks.** Of the matplotlib settings stored in a
  recipe, those about appearance are applied: fonts, sizes, colours, lines,
  ticks, axes, legend, layout and the look of the saved image. Settings of the
  author's machine are left out. Any other setting is answered with a message
  that names it, and saving no longer records it.
- **The editor saves beside a recipe in one step.** A recipe opened by a link is
  edited where it really is. When the image, caption or data folder beside it is
  a link, the change is not saved, and the editor says so. A linked data file is
  replaced by the new file, and the file it led to stays as it was.
- **Project files open as pictures or download.** `api/file-content` shows PNG,
  JPEG, WebP and GIF in the browser; every other type is a download. The
  editor's own viewers show SVG, PDF, audio and video as before.
- **Images by web address come from public addresses**: PNG, JPEG, WebP and GIF,
  up to 20 MB, within 20 seconds. Drop the file on the canvas when it is on your
  own network.
- **LaTeX text on your own computer runs with TeX's own limits**
  (`openin_any=p`, `openout_any=p`, `shell_escape=f`). A preamble that reads a
  file by its full path has to name it another way.
- **The local editor and its terminal answer their own page.** Programs without
  browser headers are served as before.
- **The editor is built with scitex-sdk 0.5.34.** File names in the chat and
  names in the element inspector are always shown as text.
- **MCP tools without a function say so.** `align_panels`, `align_smart`,
  `distribute_panels`, `save_bundle` and `reproduce_bundle` answer with an error
  that names the Python call; they reported success before without doing
  anything.

### Removed

- `figrecipe._serializer.recipe_to_dict`, which nothing used.

### Fixed

- A lifted legend, a hitmap and a picture used in `fr.compose` are written and
  read inside the project like every other file of a figure. In a host, an SVG
  shows the pictures that are embedded in it.
- The REST API answers 503 with `retryable` when other figures are being drawn.
- A figure with several panels and a figure caption passes its own check when it
  is saved.
- `ax.scatter(..., c="red")` with exactly three points draws them red.
- `fr.sns` functions draw on a figrecipe axes without `hue` or `color`, and
  their legends too. `size_norm` and `hue_norm` survive in the recipe.
- **The Details panel changes the plot you click.** The Style section with the
  colour picker, line width, marker and name appears for the selected line, bars,
  points or area, and a change reaches that plot only, also next to a reference
  line and in composed figures whose panels repeat an id. A colour is saved once,
  when the picker closes. A value matplotlib does not accept is answered with a
  message and the figure stays as it was. A setting that cannot be changed there
  is refused; it was reported as saved before.
- **Title, axis labels and legend are those of the selected panel**, and a change
  is saved in the recipe. Moving a panel by numbers and hiding a legend show on
  the canvas only; the editor says so.
- A thin line can be clicked again after an edit, and a line width or point size
  that the recipe names is the one the canvas shows.
- `fr.save` and `fig.savefig` check the saved recipe, and `fr.reproduce` opens a
  ZIP bundle, inside `project_files` too.
- A recipe whose single data table lies in a subfolder is read from the path it
  names.

## [0.55.2] - 2026-12-23

The first published release of the 0.55.1 changes below; 0.55.1 was tagged but
not published, because an ignore rule left one icon of the editor out of the
package.

## [0.55.1] - 2026-12-23

### Changed

- **The editor is built with scitex-sdk 0.5.30** (was 0.3.18). Tables show every cell
  exactly as the file says, file names, diagrams and Markdown are always shown as text,
  and the chat panel shows only the status that applies.

## [0.55.0] - 2026-12-22

### Added

- **Plot tools return `warnings`.** `plt_plot`, every per-type plot tool and
  `create_figure_from_spec` list what is wrong with the finished figure as
  `{"code", "message"}`, empty when all is well. The codes are stable:
  `marks_outside_axes`, `tick_labels_overlap`, `bar_axis_not_zero` (a bar
  chart whose axis leaves out zero) and `missing_glyphs`.

### Changed

- **The bars of one series share one color** in declarative specs and
  `plt_bar`. Each bar used to get the next palette color, which reads as
  different groups. Give `colors: [...]` for one color per bar.

### Fixed

- **A limit that cuts the data now clips it.** The SCITEX style draws without
  clipping so that marks lying on a limit stay whole; with
  `ylim=[1.0, 1.15]`, bars ran from the axes down over the tick labels and
  made the image very tall. Each call is now clipped when a limit cuts its
  data, and the recipe records it. A `clip_on` you set yourself is kept.

## [0.54.1] - 2026-12-22

The first published release of the 0.54 changes below; 0.54.0 was tagged but
not published. One test expected a fixed number of month labels, which depends
on the fonts of the machine; the package itself is unchanged.

## [0.54.0] - 2026-12-22

### Changed

- **A repeated label on x is an error in line and bar charts.** Two points
  that are both called `10月` cannot be told apart. Give each its own name, for
  example `2025年10月` and `2026年10月`.
- **ISO dates in `plt_plot` use a true date axis**, so a numeric `xlim` is
  refused there; give dates instead.

### Fixed

- **Plot tools accept dates and labels as x.** `plt_line` rejected
  `x=["2025-10", "2025-11", ...]`, so a monthly series ended up drawn over
  1, 2, 3. `plt_line`, `plt_scatter`, `plt_errorbar`, `plt_step`, `plt_stem`,
  `plt_fill_between`, `plt_stackplot`, `plt_semilogy`, `plt_bar` and the
  `fr_` line family now take numbers, dates or labels, inline or as a CSV
  column, and `create_figure_from_spec` follows the same rules. Dates sit at
  their true time and labels in the given order; ticks show the text as
  written, as many as fit, and the recipe reproduces them. Mixed types,
  repeated labels and different lengths raise a clear error.
- **`fr_line` no longer ignores its x values.** `xx` was dropped without a
  word and the line drawn over 0, 1, 2, ...
- **Shaded bounds can be CSV columns**, as `fr_shaded_line` always said, and
  `plt_line` draws the `yerr` it accepts instead of failing.
- **Recipes keep what a spec adds.** Custom ticks, significance brackets and
  text notes given in a declarative spec were drawn but not recorded, so a
  reproduced figure lacked them.
- **MCP `skills_get` returns the page.** It always failed with
  `structured_content must be a dict or None`. It now returns the page as
  text, and an unknown page name lists the pages there are.
- **Diagram tools create the output folder.** `diagram_render` and the
  Mermaid, Graphviz and YAML exports failed when the folder in the output
  path did not exist yet.

## [0.53.2] - 2026-12-15

### Fixed

- **A recipe opened through a symlink finds its data.** A pipeline may save a
  figure in a run's output folder and link a stable name to it
  (`figures/x.yaml` -> `../run_out/figures/x.yaml`). The loader looked for
  the data folder only beside the link, so opening the stable name failed with
  a missing-data error. It now looks beside the real file first, then beside
  the link. The editor's figure list shows such a recipe once, under its
  shortest path, instead of twice.
- **Editor errors never show a server path.** Every error the editor API
  returns now has absolute paths rewritten at the response boundary: a path
  inside the project becomes project-relative
  (`Data file missing: figures/x_data/a.csv ...`), any other becomes
  `[server path]`. The full text stays in the server log.

## [0.53.1] - 2026-12-15

### Fixed

- **Recipes no longer depend on the host's installed fonts.** The CJK face
  that figrecipe appends to the font chain (so Japanese, Chinese and Korean
  text never renders as empty boxes) used to be saved by name. Two hosts with
  different fonts therefore wrote different recipes, and different
  content-derived ids, for the same figure. The recipe now saves the request
  (`figrecipe:cjk-fallback`), even on a host with no CJK face. Replay
  resolves it to the replaying host's face, so rendering is unchanged.
  Recipes saved earlier still load and replay as before. The face that was
  actually resolved goes into the active scitex-clew run's metadata
  (`figrecipe_fonts`), never into the recipe. A font list you set yourself is
  still recorded verbatim.

## [0.53.0] - 2026-12-15

### Added

- **Reproducible recipes with `SOURCE_DATE_EPOCH`.** When the standard
  reproducible-builds variable is set, a saved recipe's `created` and every
  call's `timestamp` are that time (UTC), and an auto-generated figure `id`
  is derived from the recipe content, its file name and its data files. The
  same script now writes a byte-identical recipe on every run, so a
  committed recipe no longer shows drift after an unchanged redraw; different
  figures still get different ids. An id you set, or one loaded from a
  recipe, is never replaced. Unset, nothing changes. Diagram recipes and
  bundle specs use the same time stamp.

## [0.52.0] - 2026-12-13

- **Faster save, compose and diagram export; same output.** General
  changes, each behaviour-preserving:
  - `load_recipe` parses identical recipe text once per process (cache keyed
    by the SHA-256 of the text, never by path or mtime, so an edited file is
    re-read at once; bounded to 32 documents; every caller gets its own
    copy). `compose` reads each source recipe several times, so it gains the
    most.
  - The reproducibility check still re-renders the figure and its replay on
    every save; those two comparison images are scratch files, so they are now
    written with fast lossless PNG compression (identical pixels). The files
    you keep are written exactly as before: a validated and an unvalidated
    save of the same figure are byte-identical.
  - The check's image comparison computes one integer difference of the two
    images and derives MSE, maximum difference and the changed region from
    it (the same values as before, without three float64 copies).
  - The content-aware crop finds the content box with a uint8 band test
    instead of int16 copies of the whole image (same mask, about 10x faster on
    a full-page raster).

  Measured on one machine against 0.51.0: `compose` of two panels -17%,
  `reproduce` -48%, diagram export -14%, PDF save with the check -14%.

## [0.51.0] - 2026-12-12

- **Stacking also groups siblings by file name and suffix.** Nodes left
  over after stacking by label, with the same role, state, shape and edge
  signature, are grouped by one file name across directories
  (`runs/**/result.json (708)`, one run directory each), then by one
  file-name suffix (`src/**/*.py (5)`), titled by the directories' common
  prefix. A provenance graph of 794 nodes (791 archived inputs, each in its
  own run directory) now draws as 12 boxes instead of 754.

## [0.50.0] - 2026-12-12

- **Graph drawings stack sibling nodes into one box.** The rule is general:
  it knows nothing about file types or directory names. `render_graph`
  draws nodes that share all of the following as ONE box: a caller-given
  `stack` label (a parent directory or a file-name pattern), the same
  `kind`, state and shape, and an identical edge signature (same producers,
  same consumers). The box is titled with the pattern and a count
  (`data/raw/*.csv (12)`, `figures/*.png (5)`) and lists the first members.
  `stack_min` (default 2; below 2 disables) sets the smallest group; the
  result's `stacks` maps each stacked box to its members. Nodes connected
  differently, or in a different state (a failing file), are never merged.
  With Graphviz each box gets its own height, so one tall stack does not
  make every box tall.

- **Graph drawings write real SVG text.** `render_graph` now emits SVG
  `<text>` (`text_as="text"`, its new default) instead of one outline path
  per glyph: a claim graph's drawing shrinks about four-fold and its labels
  become selectable and searchable. `Diagram.to_svg(text_as=...)` and
  `diagram_to_svg` take the same option (default unchanged: `"path"`).

## [0.49.4] - 2026-12-12

- Fix: graph drawings with many long labels took minutes each. The graph
  renderer cut an over-wide label by dropping one leading character at a
  time and measuring the text after each drop, so a claim graph with
  hundreds of long input paths made Clew's evidence export take about half
  an hour for one paper. The cut point is now bisected, keeping the same
  longest tail that fits, and repeated measurements are cached.

## [0.49.3] - 2026-12-09

- Keep file and recipe references within the selected project in the hosted
  editor so bookmarked links and API requests can use relative paths.

## [0.49.2] - 2026-12-09

- Declare `.recipe.yaml` and `.recipe.yml` files for the Hub Open with
  menu so collaborators can open an existing project recipe in FigRecipe.

## [0.49.1] - 2026-12-09

- The standalone editor follows the operating system theme unless the user
  chooses a theme, and uses the shared SciTeX icon in its header.
- Set `FIGRECIPE_AI=0` to hide the Console and Chat pane in standalone mode.
- On Windows, the GUI launcher uses the platform process check to determine
  whether an existing editor is still running.

## [0.49.0] - 2026-12-07

- The Figure editor fits the page to the available width on first arrival
  and preserves pan and zoom when a panel is selected.
- Zoom shortcuts apply to the Figure or Viewer pane under the pointer.
- Japanese text retains its fallback fonts when a specific font is chosen.
- The Details sections fill the pane width and support keyboard toggling.

- **Change: SCITEX data line width is 0.32 mm (supersedes 0.48.1's
  0.25 mm).** Ordinary data lines (`ax.plot`, KDE curves, single traces)
  draw at 0.32 mm (about 0.9 pt), inside the 0.5-1 pt journal range and
  clearly heavier than the 0.2 mm axes and ticks, so data reads before
  frames. Dense traces keep the 0.12 mm hairline (`lw="signal"`, e.g. EEG);
  axes and ticks stay 0.2 mm; diagram arrows follow the data width (0.32 mm).
- **Fix: a saved diagram showed as stale in Clew.** `Diagram.save` wrote the
  image and then read it back to crop it (and to watermark it, and to log its
  size). Inside a session, Clew records every file a run opens for reading as
  an input, hashed at that moment, so the diagram became an input of the run
  that wrote it: a changed diagram looked stale, and a rebuild into a store
  with an earlier run was linked to that run. Rasters are now rendered,
  cropped and watermarked in memory and written once; SVGs are rendered to
  memory, their viewBox cropped and written once (the content probe renders
  to memory too). The output file is never read back. Checked in a real
  session against a private store: the second run also recorded the diagram
  as an input because `PIL.Image.save(path)` opens with `"w+b"`
  (read-write), which Clew hashes as a read of the existing file; every
  PIL write to an output now encodes in memory and writes with `"wb"`.
- **Change: icons inside boxes.** `add_box(..., icon=..., icon_position=
  "left"|"top", icon_size_mm=None, icon_color=None)` gives a box an icon
  slot: auto-sized boxes grow by the icon plus the gap, the icon is placed
  inside the padding after layout, and the text uses the rest. New rule R11
  rejects a slot that does not fit its box, a free icon straddling a
  box/container outline and an icon off the canvas; R10 also rejects text
  overlapping an icon and measures box text against the area left by the
  slot. `add_icon` is unchanged.
- **New: the style owns the icon slot.** The SCITEX preset gains a
  `diagram:` section: `icon_size_mm: 8.0`, `icon_gap_mm: 2.0`,
  `icon_color: "#333333"`, used whenever `add_box` gets no explicit size or
  colour. 8 mm sits a little above a box's text block (title plus one line
  at 7 pt with 1.2 leading is about 6 mm), so the icon reads as the box's
  symbol, and is about 4.6x the 7 pt cap height (about 1.7 mm), well clear
  of a 2x-cap-height legibility floor (about 3.5 mm); operators found 6 mm
  icons too small on real figures.
- **Change: pack icons travel with the figure.** `Diagram.save` copies each
  pack icon it uses into `<figure>_icons/<pack>/...` next to the file (once;
  later saves do not touch the user cache) and draws it from there, so the
  in-project copy is the figure's Clew input and a provenance bundle carries
  it; the recipe lists it as `icon_assets[].file`. `copy_icons=False` keeps
  drawing from the cache; `Diagram.localize_icons(folder)` does the same for
  a diagram embedded with `ax.diagram()`.
- **Fix: icon helpers were missing at top level.** `fr.use_fontawesome`,
  `fr.register_icon_pack`, `fr.list_icons`, `fr.icon_credits`,
  `fr.render_icon_previews` and `fr.fontawesome_attribution` now resolve
  (they were only in `figrecipe.diagram`).
- **Fix: diagram recipes with numpy coordinates were not plain YAML.**
  `add_icon` kept numpy scalars, which `yaml.dump` wrote as Python-object
  tags that `yaml.safe_load` (and so `icon_credits(recipe)`) rejected.
  Coordinates are stored as floats, and diagram recipes are written with
  `yaml.safe_dump` after converting numpy values, so any non-plain value
  fails at save time instead of producing an unreadable recipe.
- **Change: diagram strokes follow the style.** Box and container outlines
  were hard-coded at 2 and 2.5 pt and arrows at 0.5 mm. Outlines now use the
  style's axes/frame thickness (SCITEX 0.2 mm, about 0.57 pt) because an
  outline frames content exactly as an axes frame does, and a diagram placed
  beside plots should draw its frames at the same weight. Arrows use the
  style's ordinary data line width (SCITEX 0.32 mm), one step heavier than
  frames, so the flow reads before the frames. An explicit
  `add_arrow(linewidth_mm=...)`, and recipes that recorded one, still win.
- **Fix: a stale installed figrecipe skill went unnoticed.** `scitex-dev
  skills install --package figrecipe` copies the package's skill into
  `~/.scitex/skills/figrecipe/public/` (linked from `~/.claude/skills`), and
  nothing refreshed it after `pip install -U figrecipe`. On import figrecipe
  now compares that copy with its own skill files and, if the copy came from
  this installation and differs, warns once per process naming the fix
  (`scitex-dev dev skills install --package figrecipe`). It writes nothing; the
  refresh is `scitex-dev dev skills sync` (scitex-dev 0.71.0), which detects and
  reinstalls every stale copy.
- **Fix: `fr.save` read its own output back.** The image was written, then
  re-opened to crop it, and validation replayed the recipe and data files the
  same save had just written. Inside a Clew session those reads are recorded
  as inputs of the run that wrote them (the stale-input effect fixed for
  diagrams above). The image is now rendered and cropped in a scratch file
  outside the project and copied in once, and validation replays a scratch
  copy of the recipe written without recording. Nothing the save writes is
  read back.

## [0.48.1] - 2026-12-07

- **Fix: text running out of the side of its own box passed validation.**
  The text-margin rules skipped the box a text belongs to, and the box-fit
  check estimated height only. A new rule (R10) measures each rendered text
  against its own box's inner width (edges minus `padding_mm`, at most a
  quarter of the width each side); a label that overflows sideways now
  fails validation like any other layout error.
- **Fix: a composed log-scale panel showed different ticks.** The style's
  3-4 tick rule skipped log axes (their `$10^{n}$` labels looked
  categorical), so matplotlib's size-dependent log locator chose the decades:
  a panel composed at another width came back with every decade labelled
  instead of the ticks in its own recipe. Log axes now get a size-independent
  locator from the view limits (every k-th decade, at most 4 labels; 1-2-5
  multiples when the range is too short for 3 decades), so the source panel,
  its replay and the composed panel show the same y-range and tick labels.
- **Change: SCITEX ordinary line width is 0.25 mm (was 0.8 mm).** The 0.8 mm
  general width (about 2.3 pt) chosen when the signal/general split was
  introduced drew ordinary plot lines far heavier than journal practice
  (data lines about 0.5-1 pt, axes and ticks thinner). Decision: data lines
  0.25 mm (about 0.7 pt); dense signal traces stay 0.12 mm (`lw="signal"`);
  axes and ticks stay 0.2 mm. The preset and the styles skill now state the
  same values.

## [0.48.0] - 2026-12-07

- **New: Font Awesome Free icons in diagrams, as vectors.**
  `use_fontawesome()` downloads a pinned release once (SHA-256 verified;
  unpinned versions and mismatched archives are refused), caches its SVGs
  unzipped under `~/.scitex/figrecipe/icon-packs/fontawesome@<version>/`
  with PNG previews beside the SVGs for browsing, and registers the
  `fontawesome@6.7.2` pack, so later builds need no network.
  `Diagram.add_icon(..., "fontawesome@6.7.2:solid/server")` draws the icon
  as vector paths. `register_icon_pack(name@version, dir_or_callable,
  license=, attribution=)` adds other packs. Recipes record each icon's
  SHA-256, pack, version and licence (`icon_assets`), the SVG is a Clew input of the session, and `icon_credits(recipe)` and
  `fontawesome_attribution()` return the CC BY 4.0 credit for captions.
- **New: local icon folders as packs, and PNG previews.** A folder such as
  an organisation's unzipped icon set registers with
  `register_icon_pack("name@version", folder)`; downloaded file names are
  addressable in normalised form (`rocket (3).svg` → `rocket-3`), unique
  stems work without their subfolder, and an `icon_mapping.csv` adds aliases
  and per-icon credits. `list_icons(pack)` lists the names, and
  `render_icon_previews(folder, out_dir=None)` writes PNG previews for
  browsing; figures still draw the SVG vectors.
- **Change: plain SVG icons are vectors too.** SVG icon files used to be
  rasterised at 300 dpi. Paths, basic shapes, groups, transforms, fills,
  strokes (width, caps, joins), opacity and a single level of `clip-path`
  are now drawn as vector paths. An SVG with gradients, nested clipping,
  masks, filters, CSS, text or dashes is still rasterised, with a
  warning naming the feature. A missing icon file now warns instead of
  drawing nothing.
- **Fix: saving into a new subdirectory failed.** `fr.save`,
  `fig.savefig` and `Diagram.save` now create missing parent directories,
  like `stx.io.save`.
- **Fix: container padding was not honoured.** Children placed explicitly
  or by `auto_layout` could sit almost on a container's edge whatever
  `container_padding_mm` said, and a container without geometry in
  `auto_layout` was not drawn. Containers now keep their padding on every
  side (plus the title reserve on top), growing if needed and never
  shrinking.
- **Fix: diagrams printed smaller than declared.** `Diagram.render` drew
  into an axes with matplotlib's default margins, so boxes, arrows and
  padding came out at about 0.77 of their `*_mm` sizes while text kept its
  true point size, and labels crowded their boxes. The axes now fill the
  figure (as `to_svg` already did): one diagram mm prints as one mm. Box and
  container outlines also no longer grow 1 mm past their declared edges for
  the rounded-corner pad; a 30 mm box prints 30 mm wide.
- **Fix: diagram text could fall below 6 pt.** Text in built-in icons was
  sized from the icon's height in mm read as points (4.8 pt for an 8 mm
  icon), and a style with smaller fonts shrank diagram text with it.
  Diagram text now has a 6 pt floor at final size.

## [0.47.9] - 2026-12-07

### Fixed

- **Fix: composed panel labels sat on tick labels and at uneven heights.**
  `fr.compose(..., panel_labels=True)` placed each label at a fixed offset
  from the axes box, so a label could cover a y tick label ("1.00"), and an
  equal-aspect image (whose axes box is shorter than its cell) dropped its
  label far below its neighbours. Labels are now measured from the rendered
  panel: each sits left of its panel's tick labels and y label, level with
  the top of the row's titles, and every label in a row shares one height.
  When a gap is too narrow for the letter, the whole row's labels move above
  the row instead. The placement is re-run at save and on reproduce.
- **Fix: composing a panel dropped its colorbar.** A colorbar is a
  figure-level record, so replaying a panel's axes left it out: a confusion
  matrix composed from its recipe lost its colorbar. Grid and mm/tiled
  composition now re-create every colorbar drawn from a composed axes, with
  its label, ticks and size, and the composed recipe reproduces it.
- **Fix: mm/tiled composition cut off ink at the canvas edge.** A panel
  label left of the leftmost panel, or the full-size text of a panel scaled
  into a smaller tile, could reach past the canvas and be clipped on save.
  The canvas now grows by exactly the overflow (panels keep their mm size);
  the save crop trims the surplus.
- **Fix: reproducing a composed recipe could colour-map the wrong image.**
  Call ids repeat across composed panels (each has an `imshow_000`), so a
  colorbar's mappable is now looked up in its own axes' replay results.

## [0.47.8] - 2026-12-06

### Fixed

- **Fix: explicit mm sizes were ignored under the SCITEX style.**
  `fr.subplots(axes_width_mm=60, axes_height_mm=40)` drew the axes at about
  78 x 58 mm, because the style's `constrained_layout` re-solved the layout.
  Any explicit `axes_*_mm`, `margin_*_mm` or `space_*_mm` now switches the
  style's `constrained_layout` off, and the axes render at exactly the size
  you asked for. Figures without mm arguments keep the style's layout. An
  explicit `constrained_layout=True` still wins, with a warning that the mm
  request is discarded. Panel labels now clear the axes title under exact-mm
  layouts.
- **Fix: SCITEX legends had a frame.** The SCITEX legend is frameless, as
  the docs always said. `ax.legend(frameon=True)` still draws a box. The
  style docs now also describe the line widths (0.8 mm by default, 0.12 mm
  with `lw="signal"`) and the 7 pt suptitle the preset actually uses.
- **Fix: `fr.compose` mixed up panels' data.** Two source panels with
  data files of the same name (for example two `barh` panels, each with
  `barh_000_width.csv`) ended up sharing one file. The composed figure then
  replayed the wrong data and failed its reproducibility check. Each panel
  now keeps its own file: the first keeps its name, and a later one gets its
  panel label as a prefix.
- **Fix: `set_yticklabels` was dropped on replay.** If you labelled bars
  with `set_[xy]ticklabels` and no `set_[xy]ticks`, the labels were lost
  when the recipe was reproduced. Ticks outside the visible range were being
  counted against the labels. Now only the ticks in view count, so the labels
  come back and the check passes.

## [0.47.7] - 2026-12-06

### Fixed

- **Fix: new figures landed at the project root.** In a project with a
  top-level `figures/` folder (the SciTeX templates have one), a New Figure,
  a gallery copy and a composed canvas now go into `figures/` together with
  their data. A working directory without that folder keeps its root, and
  the editor never creates the folder.
- **Fix: Save gave no clear confirmation.** The Save button now reads
  "Saved" for a moment, and the toast names the file relative to the
  project (`Saved: figures/composed.png`) instead of the server path. The
  coloured dots on the Figure, Panel and Data tabs are group colours, not
  unsaved markers. The Data pane's note on typed-in values no longer uses
  the internal word "clew".

## [0.47.6] - 2026-12-06

### Fixed

- **Fix: reopening a figure re-clipped its first plot.** Fitting the blank
  panel fixed the live view, but the record kept the empty panel's saved
  `final_xlim`/`final_ylim` (0..1). The editor's snapshot save wrote those
  back, so the next replay clipped the data again. The record's frozen view
  is now dropped when a blank panel receives its first data.

## [0.47.5] - 2026-12-06

### Fixed

- **Fix: the first plot into a new figure ran off its axes.** A blank recipe
  replays its saved view, matplotlib's empty 0..1 default, through
  `set_xlim`/`set_ylim`, and that switches autoscaling off. Plotting
  `data/sample.csv` (x 0..7, y 0.8..7.9) into a New Figure therefore drew
  past the frame. The editor's plot action now fits a blank panel to the
  data it receives. Limits the user set on the panel are kept.
- **Fix: the address bar showed the server's directory layout.** `?recipe=`
  held the absolute recipe path (for example
  `/app/data/users/<user>/proj/<project>/...`). It now holds the path
  relative to the working directory, which the server already resolves, so
  a reloaded or shared URL opens the same recipe.

## [0.47.4] - 2026-12-05

### Fixed

- **Fix: a source checkout served an editor older than its source.** The
  built editor under `_django/static/figrecipe` is tracked, but frontend
  changes landed without rebuilding it; only the release job rebuilt it for
  the wheel. A Hub mounting the 0.47.3 tag therefore still read "No figures
  yet" for a project's own recipes. The bundle is rebuilt, `npm run build`
  now stamps the SHA-256 of the frontend source next to it, and a test
  refuses a bundle whose source has moved on.

## [0.47.3] - 2026-12-04

### Fixed

- **Fix: a project's own figures were unreachable from an empty editor.**
  A Hub project created from a template ships `figures/sample_plot.yaml`,
  yet FigRecipe opened on "No figures yet" and pointed at a file tree the
  host page need not show. The Figures row, the empty Figure canvas and the
  empty Panel viewer now offer the recipes `api/files` lists; a click opens
  one through the same path a tree click takes.
- **Fix: recipe detection read only the first 2 KB.** A saved recipe puts
  its style block under `figure:`, so its top-level `axes:` sits ~5 KB in
  and was found only by accident inside `pie_show_axes:`. The check now
  scans the text it already reads (bounded).

## [0.47.2] - 2026-12-04

### Fixed

- **Fix: a steep arrow left from the wrong place.** An arrow end kept its
  clearance by stepping along the arrow (`clearance / |cos|`, up to a quarter
  of its length), so in a column fanning into one box each tail slid toward
  the target and seemed to leave from the box below. Ends now step straight
  out of the box at their anchor; horizontal and vertical arrows are
  unchanged.
- **Fix: `render_graph` labels overflowed their boxes.** Box widths came
  from a per-character guess and `Diagram.to_svg` drew on default subplot
  margins (one diagram mm was ~0.78 mm on the page, while text keeps its pt
  size). `to_svg` axes now fill the figure, and `render_graph` sizes boxes
  from the measured text width, cutting a too-long line to "…tail".
  Edges sharing a box side meet it at spaced points, ordered by the far end.

## [0.47.1] - 2026-12-03

### Changed (breaking)

- **figrecipe no longer reads `.env` files.** Since 0.45.2 the first
  public-API call walked `.env` files from cwd up to `$HOME` and exported
  their `FIGRECIPE_*` entries. SciTeX packages do not read `.env`. figrecipe
  settings (`FIGRECIPE_*`, `SCITEX_PLT_*`, `SCITEX_DIR`,
  `SCITEX_ALLOWED_HOSTS`) come from the process environment, and figrecipe
  files live under `{~,<project-root>}/.scitex/figrecipe/` (scitex-config
  `local_state`). If you kept these settings in a `.env`, export them in your
  shell instead. Requires `scitex-config>=0.4.1`, which no longer loads
  `.env` implicitly either.

## [0.47.0] - 2026-12-03

### Added

- **`figrecipe.diagram.render_graph(nodes, edges, layout="auto")`: figrecipe's
  graph-rendering engine.** It takes graph data (nodes with title, subtitle,
  extra lines, shape and a `GRAPH_STATES` state; edges with optional labels)
  and returns a `DiagramSVG` with every node's box. The layout uses Graphviz
  `dot` when that system binary is on PATH (`layout="dot"`), or figrecipe's
  own layered left-to-right layout on a canvas sized to the layers. Graphviz
  is an optional system dependency of figrecipe; callers such as scitex-clew
  claim graphs need neither Graphviz nor drawing code.
- **`Diagram.to_svg()`: fast in-memory SVG for web pages.** It returns
  `DiagramSVG(svg, width, height, boxes)`. It crops to the drawn artists
  instead of scanning pixels, draws on a pyplot-free Agg figure (no GUI
  backend start-up), writes no files and is byte-stable. Measured on a
  46-box layered graph: 0.4 s instead of 4.3 s. `render(validate=False)` and
  `to_svg(validate=False)` skip the layout rules.

### Changed

- The double-column (185 mm) width warning fires on `save()`, not every time
  a diagram is built.

## [0.46.2] - 2026-11-29

The first published release of the 0.46 line. The v0.46.0 and v0.46.1 tags'
release runs stopped in their test steps, so neither was published; 0.46.2
carries the same features plus the fixes listed here and under 0.46.1.

### Fixed

- `tests/figrecipe/_rest`: requests run with the package's own `ALLOWED_HOSTS`
  and no middleware, whatever another test module configured first, so the
  SDK contract suite no longer gets Django's HTML 400 for its test host (the
  v0.46.1 release run).

## [0.46.1] - 2026-11-29 (tagged, not published)

### Fixed

- `tests/figrecipe/_rest`: the Django app registry is made ready even when
  another test module configured settings first, so the API tests no longer
  fail with `AppRegistryNotReady` depending on test order (the v0.46.0
  release run).
- `tests/develop/test_release_controls.py`: the subprocess stall guard waits
  60 s instead of 5 s, so a loaded runner no longer fails it.

## [0.46.0] - 2026-11-29

### Added

- **REST API / MCP: `figrecipe.figures.render`** (`POST /api/v1/figrecipe/figures/render`),
  declared on the scitex-sdk operation contract and published under the
  `scitex.apis` entry point. It renders a declarative spec with inline data to
  PNG, SVG or PDF and returns the image inline (base64, with its size in mm
  and a sha256 of the checked spec); nothing is stored. Exposure
  `public_eligible`, cost `standard`, synchronous. The spec is validated
  strictly before rendering: unknown keys, `data_file`, strings where data is
  expected, style paths, plot types outside `PLOT_TYPES` and matplotlib
  keywords outside an allow-list are refused (400 `figrecipe.invalid_spec`);
  value, panel, size, pixel and output caps answer 413. Requires
  `scitex-sdk>=0.5.0`.

### Fixed

- **Fix: the figure check no longer records its temporary images with
  scitex-clew.** `fr.save(..., validate=True)` (and `validate_recipe`) render
  the figure and its replay into a temporary directory, compare them and
  delete the directory. Inside a `@stx.session` those two PNGs were recorded
  as run outputs, so `clew status` reported a new user's very first run as
  `missing` as soon as the check finished. The check now runs inside
  `figrecipe._serializer._clew.not_recording()`; the files the user asked for
  are still recorded.

- Figure skills teach direct labels and target-adjacent information (#536).

## [0.45.2] - 2026-11-28

### Security

- On first API use figrecipe now exports only `FIGRECIPE_*` variables from
  the `.env` files it finds between cwd and `$HOME`. It used to copy every
  variable, including unrelated credentials, into `os.environ`, where every
  subprocess inherited them (scitex-config#47). Process env still wins, and
  the closest `.env` still wins. Requires `scitex-config>=0.4.0`.

## [0.45.1] - 2026-11-19

- Report failed `fr.Diagram` SVG exports with the validation reason and
  offending identifiers, retaining diagnostic output without a success log.
- Preserve explicit zero and partial background alpha during PNG export while
  retaining opaque/`auto` compatibility and patch-state restoration. Existing
  artist layers and save-time recipe behavior are unchanged. See
  [explicit background alpha](docs/sphinx/explicit-background-alpha.md).
- Render content beyond the original canvas before deterministic raster
  content crops, including output-DPI text extents and requested margins.
  Keep replay/hitmap extents aligned without changing validation thresholds
  or pixel budgets. Fixed-canvas exports without a requested content crop and
  vector output retain their existing behavior. See
  [outside-canvas content crops](docs/sphinx/overflow-content-crop.md).
- Include both guides, their Markdown source links and current-version HTML
  in the installed leaf documentation provider's navigation and search index.

## [0.45.0] - 2026-11-19

- **Linter: `STX-I001` (`import matplotlib.pyplot`) and `STX-I009` (`import seaborn`) are** now owned and emitted by this package, moved
  from the scitex-dev engine. Ids, severities, messages and gates are
  unchanged, so findings are unchanged; this was proven identical with
  `scitex-dev linter fingerprint` on the SciTeX examples and
  paper-scitex-clew corpus. The rules are declared only when the installed
  scitex-dev (>= 0.65.0) names this package as their owner. With an older
  engine, the engine keeps emitting its own copy.
- **Linter: the FM001–FM009 checker now ships here**
  (`figrecipe._quality._fm_checker`, a verbatim port of the scitex-dev engine
  copy). figrecipe declares the `fm-checker` capability, so scitex-dev >= 0.65.0
  skips its own copy.

- Clew provenance: a figure rebuilt by `fr.reproduce(recipe)` and saved
  unchanged records its image, recipe and data CSVs with
  `derived_from` = the files the reproduction read (recipe, its data files,
  applied overrides), so `clew.slice(level=2)` drops a run's unrelated
  inputs. Any later plot call/decoration withdraws the declaration;
  in-memory figures and bundle reproductions are never declared. Older
  scitex-clew without `derived_from` records the outputs undeclared.
- Enclose fractional recorded raster crop bounds and physical margins by
  rounding outward, avoiding trimmed edges and undersized sub-pixel margins.

- Reject invalid save validation levels before modifying output files, so
  misspellings cannot silently suppress reproducibility-failure exceptions.

- Honor root `--json` for diagram info, presets and rendering-backend discovery,
  matching their local flags while preserving text output and input errors.

- Honor root `--json` for font checks, filtered searches and inventories as well
  as the existing command option, retaining exact-font availability exit codes.
- Record and replay subplot `sharex`/`sharey` modes, preserving shared-axis
  topology and tick-label suppression. Legacy recipes remain unshared when
  the fields are absent; old sharing cannot be recovered retroactively.
- Route graph CLI creation, conversion, inspection, splitting and rendering to
  `GraphDiagram`, preserving the separate mm-based `fr.Diagram` builder. Report
  rendering-backend failures as visible CLI errors even at warning log level.

## [0.44.7] - 2026-11-12

- Transfer the compiled frontend from its validated build job into the
  package job, including the hidden Vite manifest. Record source commit,
  version and file hashes; reject stale or modified assets before packaging
  and verify the wheel contains those exact frontend bytes.
- Include the rendered-token CSRF correction and source/admission safeguards
  described below. Retain the native, frontend, artifact and publication
  gates without changing test deadlines, worker counts or coverage.

## [0.44.6] - Not published

The release attempt was stopped before publication because the package job
had not received the freshly built frontend. Its tag remains unchanged.


- Send the Django-rendered CSRF token when available so editor changes work
  with HttpOnly CSRF cookies, while retaining the cookie fallback.
- Admit release CPU jobs through the shared runner policy and bind canonical
  release tags to source promoted to main. Keep frontend, native, artifact
  and publication gates in their existing order.
- Separate release-test acceptance and refusal cases without changing the
  underlying conditions.
- Exclude the ignored working-state directory from source archives, including
  configuration filenames that VCS ignore exceptions can otherwise revive.

## [0.44.5] - 2026-11-09

- Ship the package-owned CLI dictionary in wheels and retain its canonical
  source path for source-to-wheel rebuilds. Recognize the FigRecipe namespace
  when its commands are mounted by the umbrella.
- Refresh bundled frontend version fallbacks for this release while retaining
  previously shipped hashed assets.
- Include the build frontend in development installs so the existing gallery
  distribution checks also run in fresh environments.

## [0.44.4] - 2026-11-05

- Build relative data links from the physical output directory so loaded,
  composed and embedded recipes remain readable through symlinked folders.
- Preserve existing CSV backing files when re-saving a loaded recipe in place.
- Account for the page origin inside the ruler grid when fitting a figure.
  Keep the complete image at the top-left with rulers visible or hidden.
- Size the standalone editor root to its parent content frame.
- Use `SciTeX FigRecipe` consistently for default in-app headers while
  preserving explicit custom labels and the shorter launcher name.
- Package the editor data, fit and export workflow skill with source-backed
  viewport documentation.

## [0.44.3] - 2026-11-05

- Build MCP autodoc with the actual FastMCP dependency supplied by the docs extra.
- Require the Git-aware logging auditor in development environments so ignored
  npm dependencies remain outside authored-source checks after frontend builds.

- Capture the live layout engine and subplot margins when saving, so changes
  through `tight_layout`, `set_layout_engine`, or `subplots_adjust` are replayed
  with the same geometry and pass the existing reproduction validator.
- Correct the quickstart's layered ZIP example to use `save_bundle` explicitly.

## [0.44.2] - 2026-11-04

- Mount the standalone editor header through the existing shared SDK port,
  keeping one project picker and the host-provided API documentation link.
- Keep the editor below its header within the available parent height,
  including hosts that reserve space for their own header.
- Require SDK 0.3.20 in GUI extras for the shared API action, and SDK 0.3.21
  for development audits that bind nested Vite output to authored sources.
  Keep the immutable SDK 0.3.18 build owner and retain prior hashed chunks.
- Derive both normal frontend and built-library version fallbacks from the
  Python package version, so the 0.44.2 builds report their actual version.

## [0.44.1] - 2026-11-03

- Keep sorted Data column names readable in light/dark host themes by binding
  the SDK foreground token inside the Data pane; retain role-badge colors and layout.

- Separate localized X axis/Y axis badges from unchanged table column names,
  preserving role colors, accessible labels and shared SDK table interactions.

- Keep one sample-data grid across selection updates and table switches by giving the grid and plot controls distinct React identities; prevent repeated headers and compressed cell coordinates.
- Retain previous hashed frontend chunks in source builds so cached entry scripts keep working with development static-file serving as well as collected assets.

- Track the two missing quickstart diagram PNGs with generator provenance, and check every documentation image link resolves to a jailed regular Git PNG.

- Keep all Figure, Panel and source Data tabs available, with reversible composition removal and keyboard context menus. Recorded Data stays locked until adopted.
- Preserve YAML inline versus linked CSV/NPY data identities and panel relationships; queued edits remain scoped to their original recipe/tab/session.
- Keep cached editor records owned by their recipe when creating or switching Figures; repair legacy cache entries that point at another recipe.
- Fit content at the top-left. Export only the selected Figure with a project/Figure/UTC filename, preserving panels placed at negative coordinates.

- Use the SDK React AppHeader binding in the editor and the same SDK mount for server-declared rows. Header appearance now comes from the SDK, with one project picker retained in either mode.
- Keep session-only imported data labelled as imported data, without inventing a project CSV path; preserve exact imported rows on the next read.
- Keep optional Django export imports behind the documented editor-extra boundary; defer shared chat views until request handling so handler imports do not require a populated Django registry.
- Require the published SDK 0.3.17 for React headers, selection coverage, and explicit operational project-scope support. The immutable frontend build uses that same released owner source.
- Declare project support explicitly so hosts retain authorized project choices while refusing unsupported user scope.

## [0.44.0] - 2026-10-24

- The canvas remembers size and position per figure: switching figures
  restores each one's zoom + pan exactly; a never-visited canvas still
  auto-fits on arrival.

## [0.43.0] - 2026-10-24

- Provenance chip on locked tables: the lock prompt names the recording
  recipe and call ids (language-neutral tokens, zero new backend/copy).
- Details empty state names the style door ("style, arrange, and display
  live under the tabs below"; JA translated).
- Clew-tracked indicator: recipes saved under an active clew session carry
  figure.clew_tracked (one-way stamp), the preview serves it, and the
  Figures row marks tracked figures (best-effort; clew absent in this env).

## [0.42.0] - 2026-10-24

- Backend coherence for the Figure -> Panels -> Data model: UI plots now
  persist to the recipe (YAML gains the call, arrays externalize to per-call
  CSVs, the adjacent PNG refreshes), so replay reproduces what the canvas
  shows; param tweaks refresh the PNG too.
- GET datatable/data serves element_data_map (element -> table columns +
  row indices, single-row only when provable, unmapped elements omitted).
- Highlight both directions, highlight-only: badged columns emphasize their
  canvas elements (no selection steal); selecting an element highlights its
  table rows (value-matched, sort-proof).

## [0.41.0] - 2026-10-24

- Working tables dropdown in the Data pane (the toggle used to open nothing): open tables with per-table Delete (closes tab + linked figure), Escape/outside-click to close.
- Entry options explain themselves: one-line sublabels under Import CSV / Paste data / Load sample / Load from project (JA translated).
- Row + buttons hug the last item instead of the far right edge.
- Details-pane Go-to-Data door removed per operator checklist; the gate test now pins the rows Tables tab as the one canonical way in.
- Token gate fix: group colors moved from a --grp custom property to inline styles (no silent fallbacks).

## [0.40.0] - 2026-10-24

Model rows v2 (operator GUI checklist, all verified live + gated):

- 1 Figure = 1 Canvas: the Figure page renders only the selected
  figure's panels; selecting a figure switches to its canvas.
  Panel letters restart per canvas; remove keeps selection on the
  same canvas. Undo, viewport, export and the OBJECTS tree stay
  global by design.
- Rows list canvases as "Figure 1, 2, ..." (paper-style, tooltip names
  the recipe file); Panels lists the active canvas's panels; fold
  cascades downward (upper rows include the ones beneath).
- Group colors replace the "Panels/Data for X" text: each figure owns
  a color, its panel items carry it, the active data item carries the
  selected panel's color; hovering an item highlights its relatives.
- Per-row + button: new figure, new panel on the selected canvas
  (needs a selected figure), add data (needs a selected panel).
- Underscore tab styling throughout, no pill badges.

## [0.39.1] - 2026-10-24

- Release pipeline SDK pin re-resolved to the genuine 0.3.11 release
  merge e403479 (was a 0.3.9-era commit hash carried forward without
  re-resolving, which the pipeline's source/version assertion
  refused). No dependency change: the tree already built and tested
  against SDK 0.3.11.

## [0.39.0] - 2026-10-24

- Model rows v1: Figures / Panels / Data stacked navigator with
  entity jump buttons (superseded by v2 above).
- Test isolation fix: presets module imported at top so a JA
  override fixture cannot bake env into the import-time snapshot.
- i18n catalog backfill + dead-entry cleanup; tree empty-state
  Data door restored (pre-push gate).

### Added (operator UI batch 2026-10-23, branch feature/sac-figrecipe-23c386cd)

- Plot tab renamed Panel (mental model Figure→Panels→Plots→Data); pane id
  and storage keys kept.
- Empty Panel is guidance-only ("No figures yet" + Go to Data); example
  block and template grid removed, all empty surfaces point at Data.
- Data tab is table-first with direct cell input; figure-recorded
  (incl. clew-provenance) tables are read-only until explicit Edit-table
  adoption; tab strip is the SDK shared FileTabs.
- Figure tab: Figure/Axes Align are SDK SelectorNavs; Rulers toggle
  collapses tracks; Fit/zoom stand down until canvas registers controls.
- Active app-tab state in the SDK CTA token (`--color-cta`).

## [0.38.0] - 2026-10-23

Operator UI batch (branch feature/sac-figrecipe-23c386cd):

Datatable revision safety + error-state retry, SSoT header adoption
(PR #466-#475):

### Added
- Datatable revision-gated project saves: stale writes refused
  (PR #469).
- Datatable failed loads render an error state with retry (PR #471).
- Shared SSoT header row adopted in FigRecipe templates (PR #466).

### Fixed
- Standalone editor respects stored theme instead of forcing dark on
  boot (PR #468).
- Injected fetchImpl binding so the Files pane loads (PR #473).
- Single header row in the standalone editor (PR #474).
- Plot-tab onboarding strip dropped; app-side launcher space reserves
  reclaimed (PR #475).
- JA catalog coverage backfilled for 50+ frontend strings (PR #472).

## [0.36.4] - 2026-10-15

Leaf-migration pilot, logging ownership, composition adoption (PR #453, #454,
#455, #456; composition/diagram source-adoption):

### Added
- Leaf `mount_policy` jail declaration in the Django manifest (PR #456, on top
  of the #455 login boundary): login_required + touches_files with a
  user-scoped jail (working_dir_param `working_dir`, path_params `path`,
  `recipe`, `recipe_path`) — verbatim SDK FIGRECIPE reference, so the hub
  generic mount enforces containment with zero per-app host code.
- Deterministic composition layout helpers: radial positions and Poisson-disk
  sampling (pure NumPy, seeded), circular-layout trig dedup onto the tested
  helper, dimmed `context` emphasis level, and named compose layout aliases
  (single/side_by_side/stacked/triptych/quad).

### Fixed
- Exact content rendering uses scitex-logging's plain stdout writer without
  builtin print, while preserving the existing newline, return value, aliases,
  and caller-controlled flushing. Require scitex-logging 0.2.3 in the owning
  SciTeX and developer extras, and scitex-dev 0.62.4.dev0 in the developer extra
  for mandatory auditor activation; missing logging retains its installation hint.
- Unserializable recorder kwargs no longer vanish into a silent `str()`
  fallback (explicit marker instead).

### Changed
- CI is the canonical org-shared `ci.yml` only; the four legacy per-repo
  workflows are removed (PR #453).

## [0.36.2] - 2026-10-10

Recorder and Django fixes since 0.36.1 (PR #447, #448, #449, #450; main #440, #441):

### Fixed
- A hidden `ax.bar()` / `ax.imshow()` no longer replays drawn (visible: false
  annotated at their own record sites; MSE 9129.84 / 23248.60 -> 0.00).
- `ax.cla()` now resets the axes' recorded state, not just its live artists.
- `line.set_data()` / `line.set_color()` after draw now reach the recipe
  (save-time final-state re-read; MSE 802.13 / 563.65 -> 0.00).
- `ax.add_line()` / `ax.add_artist()` / `ax.add_collection()` are now recorded
  via serializable specs and replayed (-> 0.00).
- Standalone shell renders the request language (`shell_lang` at both
  consumers; JA no longer renders `<html lang="en">`).
- Mount docstring names both apps so hosts keep chat models.
- Tests expect the SDK 0.3.4 `scitex_sdk_ui` Django label.

## [0.36.1] - 2026-10-08

Migrate completion install to drop-in contract v1 (PR #445):
vendored completion module (stdlib+click only), atomic+idempotent
drop-in write, never touches rc files.

## [0.36.0] - 2026-10-02

### Added
- Canonical SDK 0.3.0 app/UI ownership, public frontend exports, and project
  capability checks across the standalone and hosted editor entry points.
  Hosted file access resolves the SDK project provider and storage capability;
  the caller's working directory does not authorize a project.

### Changed
- Include the generated documentation images, fonts and source links in the
  wheel, so installed documentation resolves its actual served assets.
- Load the optional-capability error helper before guarded logging imports, so
  unavailable logging reports the owning `figrecipe[scitex]` hint.
- The frontend source pin now matches the immutable SDK source published as
  0.3.0. Native npm, strict app/library builds and owning frontend controls run
  before tag artifacts are built.
- CI verifies the reused image digest and places each job's temporary files,
  state and caches in its own runner scratch. The full owning dependencies must
  install successfully, and end-to-end save/info assertions run with RUN_E2E=1.
- Legacy plotting import checks now exercise FigRecipe's current plotting and
  demo owners. The protocol and packaging controls retain their original
  assertions and use the published scitex-dev 0.62.1 source audit.

### Changed
- **figrecipe's status, progress and CLI output now go through scitex-logging
  instead of a bare `print`.** A `print` in library code writes unconditionally
  to stdout, so a caller cannot silence, redirect or level it — the ecosystem's
  PS-220 rule forbids it, and the tightened scitex-dev audit (v0.60.2) turned
  figrecipe's 220 of them into a red gate on every PR. `_utils/_console.py` now
  carries one transport per kind of output, each matching a carve-out the rule
  recognises structurally rather than by comment: `get_logger` for diagnostics,
  `get_console` for human-facing stdout (CLI results, report tables, demo runs —
  same stream, plus a level), and `render_content` for the outputs whose exact
  bytes are a published contract (`--version`, the completion script). Every
  module emits through one of them; `console.info`/`.warning`/`.error` replaces
  the prints, so output is filterable by level and redirectable by the caller.
- **An optional dependency that is missing now names the extra to install.**
  `_utils/_optional.py` wraps the hard imports of the extra-only distributions
  (`PIL` → `[imaging]`, `django` → `[editor]`, `networkx` → `[graph]`,
  `fastmcp` → `[mcp]`, the `scitex_*` readers → `[scitex]`) so a fresh install
  without them reports *which* extra supplies the capability instead of a bare
  `ModuleNotFoundError`, and the dependency shape is visible to a static reader
  (PS-233). The guard does not degrade the capability: the error is re-raised, at
  import time for a module-level import and at call time for a lazy one.

### Fixed
- QR diagnostics now load when the public QR capability is requested, so an
  optional logging guard cannot import the plotting utility graph during bare
  package startup. The same QR function and export remain available.
- The Sphinx image-generator source uses the canonical console transport, so
  rebuilding the shipped documentation retains the output contract.
- **The removed-artist check could not see the case it exists for, and missed
  most plotters besides.** `fr.save` warns when a figure holds fewer artists than
  its recipe still draws, but the check was handed only the `calls` half of the
  axes record — while `ax.text()`, `ax.annotate()` and the reference lines are
  recorded as `decorations`. A text drawn and then removed (the shape this check
  was written for) therefore passed silently. Both halves of the record are now
  counted, and the plotting vocabulary is taken from the recorder's own list
  rather than a copy holding 24 of its 49 names: the other 26 (`vlines`,
  `hlines`, `fill`, `quiver`, `psd`, ...) could have their artist removed with no
  warning at all. Methods whose artist the live count cannot see (`table`,
  `legend`, the axis setters) stay deliberately excluded — counting them would
  warn on a figure that lost nothing.
- **A recorded call whose artist was removed no longer reaches the recipe.**
  The check above reports the divergence; this closes it. At save time the
  record is reconciled to the artists the live figure actually holds, so a figure
  that draws an artist and then removes it saves a recipe that describes the
  figure it saved — and `validate=True` no longer rejects a figure that is
  correct (the card's headline case measured MSE 353.09 and an *error*; it is
  0.00 and valid now, and a removed `vlines` goes from a silent MSE 48.72 to
  0.00). An artist's liveness is read off the figure itself: `Artist.remove()` and
  `ax.cla()` are removals, `set_visible(False)` is not — the artist is still the
  axes' business, and dropping its call would delete the data behind a series a
  user may toggle back on. A call that created several artists and lost only some
  of them keeps its record (the record cannot express half a call), as does a call
  that another surviving record references (`contour` → `clabel`), and the drop is
  announced by name rather than performed silently. The drop is keyed on the
  RECORD's identity, not on its recorded id: a recorded id is the user's own
  `id=` kwarg whenever they pass one, so two calls can share it, and keyed on it
  the later call's entry overwrote the earlier, removed one's — which silently
  disabled the drop for exactly the "remove it, then re-plot under the same id"
  case (`plot(id="dup")` → `remove()` → `plot(id="dup")` kept both calls; it
  drops the removed one and validates at MSE 0.00 now). The count check above
  stays the catch-all for the paths that record outside the artist funnel
  (`ax.bar()`, `boxplot`, the legend wrapper). Measured over the repo's own
  gallery — all 49 demo plotters, faithful figures — zero calls dropped and zero
  warnings, the same 49/49 as before the repair. Not repaired, and measured
  rather than assumed: `ax.cla()` drops the calls its axes recorded (the recipe
  no longer claims them) but the figure still fails validation at MSE 428.51,
  from a small high-contrast region and not from the removed artists — the
  whole-image difference between the figure and its replay is 0.006 mean, 1/255
  max, while validation reports 428.51 — so the remaining divergence is a
  separate root cause, still open. An artist whose HANDLE is mutated after the
  call (`set_linewidth`, `set_data`) is likewise untouched: only removals are
  this slice's business.
- **An artist HIDDEN after being drawn is no longer drawn by the recipe.**
  `line.set_visible(False)` before saving left the call in the record exactly as
  it was made, so the replay painted an artist the saved PNG does not show — and
  the DEFAULT `fr.save(fig, path)` path then RAISED on a figure that is correct
  (measured 406.02, 1.8% of pixels changed; a hidden `axhline` 198.34 and a hidden
  `ax.text()` 353.09, while a hidden `scatter` at 21.04 and a hidden `vlines` at
  48.72 passed the pixel validator in silence with the recipe still wrong). At
  save time the record gains the artist's FINAL visibility (`visible: false`), so
  the replay builds the artist and leaves it unpainted, and all five go to MSE
  0.00 — as do a hidden `fill_between` (2362.62 → 0.00) and a hidden `hist`
  (20760.35 → 0.00). The call is kept, not dropped: a hidden artist still carries
  the user's data, matplotlib keeps it in `ax.lines`, and hiding asks not to paint
  a series, not to forget it. The same conservatism as the removal repair guards
  the write — a call is annotated only when EVERY artist it made is still on the
  figure and all of them are hidden (a half-hidden call is not expressible as one
  `visible`), and only when the REPLAY honours the kwarg, decided from the
  reproducer's own dispatch table plus matplotlib's own `Axes` signature rather
  than from a list kept here. Measured, that refuses `pie` and `streamplot`
  (closed signatures — the kwarg would make the recipe unreplayable) and the four
  methods with a special replay handler (`boxplot`, `graph`, `stem`,
  `violinplot`). What it does not reach is measured too, and unchanged: an artist
  whose call records outside the recorder's artist funnel (a hidden `bar`,
  9129.84, and a hidden `imshow`, 23248.60, are still replayed drawn), and a call
  that hides only SOME of the artists it made (a hidden `errorbar` line while its
  cap lines stay visible, 387.38 — no single `visible` value can describe it).
  Nothing is written for a figure that hides nothing, and hide-then-show leaves
  the recipe alone because the net live state is what it describes. Reported
  without a warning, deliberately: hiding a series is a deliberate act and the
  recipe now matches the figure, so a message per hidden artist would only dilute
  the one the removal repair raises when a recipe has LOST data.

## [0.35.0] - 2026-09-19

### Added
- **The data pane and canvas now meet the operator's augmented acceptance
  (cards 7692/7694).** Five gaps the first review round left open.
  - **Undo AND redo.** Undo alone could not recover the case its own existence
    creates — deleting the wrong column, undoing it, then wanting the delete
    back. Every undo parks the state it reversed, redo puts it back (Ctrl+Shift+Z
    or the header button, same pane-scoped capture rule as Ctrl+Z so one
    keystroke never reaches the canvas too), and any new edit clears the redo
    branch, which no longer follows from what is on screen.
  - **Duplicate column** (definition + every cell, inserted right after itself,
    named with the module's unique-name rule) — "create/rename/delete" was not
    the whole set the acceptance names.
  - **Deleting a column assigned to X or Y now says so and clears it in the same
    step.** The delete asks `assignmentImpact` first, so the confirm reads "It is
    the X column — that assignment will be cleared", and the selection
    reconciler drops the name atomically: no chip or plot binding is ever left
    pointing at a column that no longer exists.
  - **The canvas viewport survives tab changes.** Switching editor tabs unmounts
    the canvas, so a view kept in component state was thrown away on every
    switch; zoom/pan now live in the session store and a remount resumes them.
  - **The hitmap selects on touch, and a selection opens the property controls.**
    Touch/pen taps are handled on `pointerup` (a tap is not reliably a click
    once `touch-action` is set) through the same `applySelection` the mouse and
    keyboard use, and selecting now opens the Details pane, where the chosen
    artist's controls live.
- **Example content and table edits belong to the project, and only on request
  (Private Beta spec, scitex-hub PR 923).** Two things the editor did to a
  project behind the user's back, both now explicit and project-scoped.
  - **No example is seeded into a project by simply opening it.** The
    empty-canvas surface POSTed `api/gallery/demo` from a mount effect, and the
    server seeds a demo recipe plus its `<stem>_data/` directory into the
    workspace — so opening a project created example artifacts nobody asked for
    (measured: `demo_first_figure.yaml` + `demo_first_figure_data/` appearing in
    an empty project on load). The example is now OFFERED ("Open an example
    figure") and written only when that button is pressed; the property "nothing
    seeds without a user request" is a tested transition table
    (`Gallery/exampleSeed.ts`), not a comment.
  - **An edited table is stored in the project, not in the server process.**
    `datatable/import` (the Data pane's CRUD write path) only set
    `editor.imported_table` — one attribute on one EditorState — so a restart (or
    a second process opening the same project) silently lost the user's edits,
    because the table had never been part of the project. It is now written
    beside the recipe as `<recipe stem>_data.csv`, under the same name the CSV
    export offers, and read back from there before the in-memory copy
    (`source: "project"`). A session whose only candidate directory is the
    process CWD stores nothing: the server's launch directory is not a project
    the user selected, and attaching their data to it is the same silent
    mis-association the rule above forbids.
- **The editor's five worst UX dead ends, fixed together (data-column and
  plot-variant card, 2026-09-16).** Each was a control that looked live and was
  not: the X/Y badges could not see the table, the table could not be edited,
  the hitmap could not select, the canvas could not be dragged, and a plot-type
  category could not show which variants it holds.
  - **X/Y columns are highlighted in the table, in both directions.** Clicking a
    column header (or any cell) selects that column for the plot and moves the
    X/Y badges; toggling a badge — or merely hovering it — lights up that
    column's header and cells. The mark carries a role attribute and the letter
    `X`/`Y`, so it is not colour alone.
  - **The Data pane edits the table for real, and a delete is undoable.** Insert
    and delete rows, add/rename/delete columns, edit cells — persisted through
    the existing `datatable/import` write path, so a reload shows the change. An
    Undo button and Ctrl+Z (only while the pane was the last thing touched, so a
    single keystroke never undoes the canvas too) restore the exact previous
    table; the last remaining column requires an explicit confirm.
  - **Plot elements are selectable through the hitmap.** Clicking resolves the
    element under the cursor and selects it visibly; background and Escape clear
    it; arrow keys plus Enter select from the keyboard. A not-yet-loaded or
    resized raster is a no-op rather than a thrown canvas.
  - **The canvas pans by drag and by touch, and shows a grid.** Left-drag or one
    finger pans, two fingers pinch about the centroid, and Ctrl+wheel / middle /
    right-drag are unchanged; the grid is a zoom-aware 1-2-5 mm ladder that pans
    and scales with the page instead of a fixed CSS pattern. A drag that starts
    on a figure still moves the figure — the marquee that used to own plain
    left-drag now takes Shift+left-drag.
  - **Pointing at a plot type shows its variants as thumbnails.** The rail's
    read-only example list became a chooser: hover/focus on a fine pointer, tap
    on a touch screen, one click to add a variant, plus "See all templates…" and
    (with a table loaded) "Plot from data columns…". On touch the chooser takes
    the tap that used to jump to the Data pane, which is why it carries that
    route itself.
## [0.34.8] - 2026-09-17

### Fixed
- **A CI leg orphaned its own ~2G scratch on every job — the EXIT trap could
  never fire.** `.github/ci/run-in-sif.sh` removed its run-unique `/tmp`
  directory from an EXIT trap and then ended with `exec nice -n 19 ionice -c 3
  python -m pytest …`. `exec` REPLACES the shell, so the trap belonged to a
  process that no longer existed: every job leaked its scratch by construction,
  which is how scitex-02 reached 270G of `ci-*` directories and a root
  filesystem at 0 bytes (host_exec could not write its own audit log; a test run
  died at 92%). The child now runs in the foreground and is waited on, so its
  exit status is still the step's status and a failing suite still fails; TERM
  and INT are forwarded to it explicitly, which is the one thing `exec` gave for
  free. Reproducing the old handoff against the new test leaves 6 scratch
  directories in `/tmp`; the fixed script leaves none. The age-gated orphan
  sweep stays as the backstop for legs killed outright (SIGKILL/OOM), which no
  trap can cover.
- **The recorder no longer turns an unserializable argument into text
  SILENTLY.** A value nothing else could handle was recorded as `str(value)`, so
  the recipe replayed a *string* where the call passed an object — the figure
  right, its description wrong, and nothing said at the only moment the caller
  could still fix it (card
  `figrecipe-recorder-str-fallback-swallows-unserializable-args-20260906`). The
  fallback now warns (`UnrecordableArgumentWarning`) naming the argument, its
  type, the text being stored, and the remedy (`list(...)`/`np.asarray(...)` of
  the values). The recorded payload is unchanged — the defect was the silence —
  and a WARNING is deliberate rather than the outright refusal the recorder uses
  for one-shot iterators (`UnrecordableArgumentError`): a text repr replays
  deterministically and is sometimes exactly what was passed, whereas a consumed
  generator can never be faithful. `np.int64`-style values are coerced to native
  Python first, so the ordinary numeric path stays silent (pinned by tests in
  `tests/figrecipe/_recorder/test__utils.py`).
- **A misspelled style key is no longer silently ignored.** `SCITEX_STYLE`
  advertises 33 keys, the applier honors a different set and the layout path a
  third — three vocabularies with no single declaration of which one a consumer
  honors — so a key that matched none of them (`style={"font_famly": "Arial"}`)
  was simply carried through the merge in `_api/_subplots.py`: no error, no log,
  and a figure that just did not change. The merge site now reports keys that
  belong to neither the loaded style nor `SCITEX_STYLE`, and names the nearest
  known key when there is one (`Did you mean 'font_family'?`). It is a warning,
  not an error, because styles merge from several sources and a key this module
  cannot see may still be honored by a consumer it cannot see — failing the call
  would break working figures, saying which key was dropped does not. The
  vocabularies themselves are NOT unified here; the measured split (15 keys never
  read by the applier, 9 owned by the layout path, 6 referenced nowhere) is
  recorded on card `figrecipe-three-style-key-vocabularies-disagree-20260907`.
- **An artist removed after being drawn is now reported at save time instead of
  passing unnoticed.** `ax.plot(...)` followed by `line.remove()` leaves the call
  in the record, so a replay draws an artist the saved figure does not show. The
  full repair is a multi-part design change (the record carries NO handle to the
  artist it created, and the `track=False` escape hatch was measured not to cover
  the family), so this takes the *detection* half: at save, where a live axes sits
  next to its record, the axes' artist count is compared against the LOWER BOUND
  the recorded plotting calls require. Fewer artists than calls means something
  drawn is gone, and a nonblocking `ArtistLifecycleWarning` says so, with the
  consequence and the action a user has. The check is conservative by
  construction — it can miss a removal, it cannot invent one — and nothing is
  removed, re-created or hidden for the user. Measured: with validation on, the
  existing pixel validator already errors on the headline case (MSE 361.4), so
  this covers the paths it cannot — `validate=False`, and sub-threshold
  differences where the pixels pass but the recipe is still not faithful.

- **A partial `style=` dict silently discarded every key you did not pass.**
  `fr.subplots(style={"font_family": ...})` replaced the whole style rather
  than overriding one key, and the keys left out did not fall back to the
  loaded style -- they fell back to literals hardcoded inside
  `apply_style_mm`, which differ from it. So a partial dict produced a third
  configuration that was neither the style nor matplotlib: measured in real
  work (2026-09-02), `axes.labelsize` moved from 7.0 to 8.0, and `style={}`
  reverted the spines too. No warning, no error. A dict is now merged over the
  resolved style, which is what callers were doing by hand with
  `{**fr.SCITEX_STYLE, ...}`; a style OBJECT is complete and still replaces.
- **The standalone editor's chat endpoints returned 500 on every call.** The
  editor runs with no `DATABASES` entry -- Django's dummy backend -- because
  figrecipe stores nothing of its own, but `INSTALLED_APPS` registers
  scitex-app's chat models and the handler registry routes `api/chat/*` to
  views that issue real ORM queries. `GET /api/chat/sessions/` answered
  `500 {"error": "settings.DATABASES is improperly configured. Please supply
  the ENGINE value..."}`, putting a Django settings diagnostic in the browser.
  The handlers now check for a usable database and answer `501` with a message
  about the feature instead: chat history is not available in the standalone
  editor. Only the three SESSION endpoints are gated -- streaming a reply needs
  no database, and `POST /api/chat/stream` returns 200 and streams without one.
  Where a real database is configured -- the hosted editor -- all of them are
  untouched and keep working. Reported by scitex-app from a reading of the
  source; confirmed here by running it.
- **`fr.save` crashed on any figure whose rcParams held a capstyle or joinstyle**
  -- every `seaborn-v0_8-*` style sets one, as does
  `rcParams["lines.solid_capstyle"] = "round"`. matplotlib's `CapStyle` and
  `JoinStyle` subclass `str`, so they passed the "already a primitive" check and
  reached the YAML writer as enum objects: `RepresenterError: cannot represent an
  object: <CapStyle.round: 'round'>`. The png was written before the crash and
  the recipe never was, so the figure was silently left without one.
- **Two recipe gaps that made correct figures fail reproducibility
  validation.** A one-point date series (`ax.plot([np.datetime64(...)], [y])`)
  was recorded as the text `"[np.datetime64('2026-08-08')]"` because the
  recorder promoted lists to arrays only for numeric dtypes; replay then
  failed with "Failed to convert value(s) to axis units" and the figure did
  not reproduce (MSE 284 on a correct figure). Date lists now take the array
  path like any other data. A custom dash pattern `ls=(0, (6, 4))` came back
  from YAML as `[0, [6, 4]]`, which matplotlib rejects, so the line replayed
  solid (MSE 240). Replay now restores the tuple before the call. Both were
  hit in a real document build on 2026-09-02 and had been read as a
  constrained_layout false positive; measured, validation was right and the
  recipes were incomplete.
- **Japanese (and Chinese/Korean) labels no longer render as blank boxes.**
  `font.family` was a single Latin family, which defeats matplotlib's
  per-glyph fallback, so every CJK glyph became tofu (the operator's pie-chart
  report of 2026-09-02). The family is now a LIST -- the requested face first,
  a CJK-capable face appended -- on every path that sets fonts: the global
  style, brand style, per-plot styles, pie/finalize, and the editor's
  re-render (which had kept a bare string and brought the tofu back on
  re-render). The CJK face is found among Linux, macOS and Windows system
  families, or named with `FIGRECIPE_CJK_FONT`; when a figure carries CJK
  text and no CJK face is usable, `save()` warns once, naming the fix.
  Requires `matplotlib>=3.6` (list families fall back per glyph from 3.6).
  Rebuilt from LLEmacs's #367 part 1 with the review fixes; #367's default
  change to `validate_error_level` is deliberately NOT included.
- **Standalone editor answers from a real address when bound to one.**
  `figrecipe gui serve --host 0.0.0.0` bound every interface and then answered
  400 to every non-loopback caller, because `ALLOWED_HOSTS` was a hardcoded
  loopback literal and `"0.0.0.0"` never matches a real interface address in
  a Host header (measured 2026-09-02). The launcher now contributes what the
  bind implies -- loopback: nothing; a concrete address: itself; `0.0.0.0`:
  the hostname plus every interface's IPv4, read from the interfaces
  (`SIOCGIFADDR`), not from name resolution, which inside a container does not
  return the LAN address -- into `SCITEX_ALLOWED_HOSTS` before Django
  configures, and `settings.py` appends that variable to the literal. Never
  widened to `"*"`. The derivation is a verbatim copy of scitex-scholar's
  (PR #137) so the three apps carry one function until it lands in scitex-app.

### Changed
- **`_django/_allowed_hosts.py` imports the bind derivation from scitex-app
  instead of carrying a copy.** The verbatim block landed in scitex-app 0.10.1
  (scitex-app #105) and got its public name, `scitex_app.hosts_to_allow`, in
  0.11.0 (scitex-app #110); figrecipe imports that name, requires
  `scitex-app>=0.11.0`, and keeps only its own wiring (`apply_bound_host`,
  `SCITEX_ALLOWED_HOSTS`). Behaviour is unchanged; the duplication the
  2026-09-02 fixes accepted as temporary is over.
- **Standalone editor: `DEBUG` now defaults OFF.** With the old default of
  `"true"`, `figrecipe gui serve --host 0.0.0.0` answered a request from any
  non-loopback address with Django's technical 400 page -- 70,205 bytes of
  traceback and settings -- to whoever sent it (measured 2026-09-02 against
  0.34.6 from PyPI). The standalone server is the one figrecipe surface that
  faces a network, so the safe value is the default; `DJANGO_DEBUG=true` opts
  back in for development. Django's dev server stops serving `/static/` the
  moment DEBUG is off, so the flip ships with its second half: a standalone-only
  root URLconf (`_django/urls_standalone.py`) that keeps serving the editor's
  own assets. `urls.py`, the module host applications `include()`, is unchanged.
- **Editor: plot-type selection is now direct.** Picking a family in the rail
  (Line, Scatter, ...) opened a template gallery that still showed an "All" tab
  plus a second row of family tabs, so you re-chose the family you had just
  picked. The gallery now shows only the chosen family (`GalleryPanel` takes a
  required `family`); the redundant tabs and the fall-back-to-"all" are gone.
  A family that ships exactly one template (scatter, errorbar, contour) adds
  that plot the moment its rail item is selected — reaching the target plot in
  one operation instead of two. The decision is a pure, unit-tested helper
  (`Gallery/singleFamilyTemplate.ts`).
- **Editor: panes collapse by a visible button, not a hidden double-click.**
  Every pane header (data table, details, figure viewer, canvas) relied on
  double-clicking the header to collapse — a gesture-only control discoverable
  only by trial. Collapse is now an explicit `.panel-toggle-btn` chevron button
  (chevron direction follows scitex-ui's `axis.ts` convention; the CSS already
  anticipated this button). `usePanelResize` no longer exposes the double-click
  path. The remaining double-click handlers in the editor are content features
  (ruler add/remove axis, caption/panel-letter edit, figure-viewer zoom reset),
  not the collapse gesture.
- **Editor: the empty-canvas label now says what it means.** The figure
  dropdown's bare "No figures" token is "No figures yet" with a tooltip naming
  the cause and the next action (add from the plot-type gallery or open a
  recipe from the file tree).
- **Editor: the app now remembers its own last project.** figrecipe persists
  the working directory it last opened under a namespaced `figrecipe-last-project`
  localStorage key — the same app-local convention as `figrecipe-app-tab` and
  `figrecipe-session` — so the preference is stored yet kept separate from the
  hub's global "Current Project" state, which figrecipe does not own. The memory
  layer is a pure, environment-defensive module (`store/lastProjectMemory.ts`)
  wired into `loadFiles`, the single point where figrecipe resolves its working
  project. (Auto-restoring the remembered directory on launch is deliberately
  not included — it would change launch behavior with multi-tenant/stale-dir
  safety implications and is left to a product decision.)

## [0.34.6] - 2026-08-16

### Fixed
- **"Add to canvas" works from an installed wheel — the gallery's recipes now
  ship with the data they reference.** 0.34.5 fixed where the gallery *looks*
  for its templates, so the panel is no longer empty; it did not ship the 57
  CSV/NPZ payloads those 18 recipes load. Every data-backed template therefore
  listed correctly, showed its thumbnail, and then failed on click:
  `_serializer/_load.py` joins each `data:` value onto the recipe directory
  literally (`file_path = base_dir / data_ref`, no globbing anywhere in the load
  path), so a reference with no file behind it is a guaranteed
  `FileNotFoundError`, not a maybe. The payloads are now tracked and packaged
  alongside the recipes, and the `.gitignore` negations are recursive so
  `**/*.csv` and `**/*.npz` cannot swallow the `*_data/` directories again.
- **figrecipe is installable on Windows.** One shipped asset was named
  `stackplot_*ys.csv`. `*` is illegal in an NTFS filename, so a wheel carrying
  it fails during `pip install` *at extraction* — the package would simply not
  install, and no amount of Linux CI would notice. The file is now
  `stackplot_ys.csv` and the recipe's `data:` line points at it. This is a pure
  rename: the `data:` value is written from the path of the file just created
  (`_serializer/_save.py`), and the arg's `name: '*ys'` — which is real varargs
  metadata and is left untouched — is never read when a recipe is replayed.
  No published artifact ever carried the `*`, since develop shipped no data
  files at all; this prevents it from becoming one.

### Added
- Guards for all three failure modes, each observed failing before being
  trusted: every `data:` reference in every shipped recipe must resolve to a
  shipped file; every shipped filename must be portable (no Windows-reserved
  character, control character, or trailing dot/space); and the assertions run
  against the *built wheel and sdist*, not just the source tree. The wheel check
  resolves each recipe's references against the archive's own members — the
  previous "at least one data file is present" form stayed green if 56 of 57
  were dropped.
- `available_categories()` is split out of `handle_gallery_available` so asset
  resolution is testable without a configured Django app registry, and it now
  logs a warning when the assets are missing or resolve to zero templates.
  Filtering everything out is not an error, which is why the original defect
  reached production with a 200 and no log line.

### Changed
- The packaging guard no longer skips itself when no PEP 517 build frontend is
  present. It fails, unless `FIGRECIPE_ALLOW_MISSING_BUILD_FRONTEND=1` says the
  omission is deliberate. These are the only tests that open the real artifact;
  letting them skip made the packaging gate one that could not fail.

## [0.34.5] - 2026-08-16

### Fixed
- **The Template Gallery is populated in an installed deployment instead of
  empty.** Every install rendered "No templates available for this category" in
  every category, because `handle_gallery_available` admitted a template only if
  its recipe yaml existed under `_EXAMPLES_DIR`, and that path was
  `_PKG_ROOT.parents[1] / "examples" / "02_plot_and_reproduce_all_out"` — a
  climb *out* of the package into a directory that is generated example output,
  never committed, and simply absent from site-packages once figrecipe is
  installed. Filtering everything out is not an error, so nothing was logged and
  the gallery just looked like it had nothing to offer. The recipes and their
  thumbnails now ship as package data under
  `src/figrecipe/_django/gallery_templates/`, `_EXAMPLES_DIR` resolves inside
  the package root, and the two `.gitignore` allow-list exceptions the assets
  need are in place so `**/*.png` and `*.yaml` cannot silently drop them again.
- **Code blocks are legible off the author's machine.** `_find_default_theme`
  searched for `zenburn-theme.el` inside a local Emacs install; when it was not
  found — which is the normal case in a container or any other user's
  environment — `faces` came back empty and every token was drawn in the default
  foreground on a light panel: present, and invisible. A built-in
  light-background palette is now the fallback, so a discovered `.el` still wins
  and everyone else gets a coloured block instead of unstyled text. The
  fallback is deliberately light-background: Zenburn's pale yellows are chosen
  to sit on `#3F3F3F`, and washing them onto the light panel that is actually
  drawn is what prompted this.
- **Example figures are publishable again — the png allow-list named dead
  directories.** The `.gitignore` negations after `**/*.png` pointed at
  `examples/01_all_plots_out`, `03_style_anatomy_out`, `05_csv_workflow_out` and
  `06_diagram_out`, none of which survived the example renumbering, so the
  blanket ignore swallowed every example image and the README's figure links
  404ed on GitHub. An allow-list that names nothing does not fail loudly; it
  quietly allows nothing. The entries now name the directories that exist, and
  the concept diagram is committed.

## [0.34.4] - 2026-07-22

### Fixed
- **Pie styling no longer blanks ticks irreversibly — the fifth and last
  `set_[xy]ticklabels([])` site.** `apply_pie_axes_visibility` pinned a
  `NullFormatter` on both axes, so any tick an author set after a styled
  `ax.pie()` rendered blank, through any handle, with no way to undo it — the
  same defect class that once shipped a heatmap to review with its frequency
  numbers gone. `set_[xy]ticks([])` alone clears ticks *and* labels, and is
  reversible. Four prior hand-searches each declared the class eradicated and
  each missed a site, so this fix ships with a guard rather than a promise:
  `tests/develop/test_no_null_formatter_traps.py` walks the AST of every
  shipped module and fails the build on the empty-list form. Real labels stay
  legal — categorical axes need them.
- **The CI audit gate now grades the commit under test.** `test_audit.py`
  called `audit_all_for_package("figrecipe")` without `path=`, so the audit
  resolved the package by a `~/proj/<name>` guess and graded whatever tree sat
  there — on the CI runner, a stale checkout. It failed honest PRs over a
  pre-commit hook that had already been deleted, and passed the eight
  violations fixed for 0.34.3 while they were still live. The audit is now
  anchored on the checkout the test file itself lives in, which is
  scitex-dev's prescribed idiom for exactly this trap.

## [0.34.3] - 2026-07-22

### Fixed
- **Django-bridge entry now loads `mobile.css` — the hub-embedded editor gets
  the mobile layout.** `src/styles/mobile.css` (stack `.editor-body` vertically
  at ≤768px) was imported only by the standalone entry (`main.tsx`), while the
  bridge entry (`bridge/bridge-init.ts`) — the path scitex-cloud actually mounts
  the editor through — imported every stylesheet *except* it. On the hub a
  390px-wide phone therefore rendered the desktop 3-pane layout: text cut
  mid-word, clipped buttons, the rail overlaying the toolbar. One import line
  puts the existing stylesheet on the path that executes.

## [0.34.1] - 2026-07-14

### Changed
- **Adopt scitex-ui's native favicon support; drop figrecipe's interim override.**
  figrecipe prototyped a `favicon_href` context var and scitex-ui adopted it as
  the shared contract (scitex-ui#65, released in 0.6.4), where
  `standalone_shell.html` now renders the `<link rel="icon">` itself, in `<head>`.
  figrecipe's own `standalone.html` was still emitting that link from its
  `extra_css` block — written before 0.6.4 existed — which on 0.6.4 produces a
  **duplicate** `<link rel="icon">` rather than the only one (the parent renders
  its copy outside the `extra_css` block, so the override never replaced it).

  Removed the override and raised the `scitex-ui` floor `>=0.1.0` → `>=0.6.4`, so
  the parent template that renders the favicon is guaranteed present. `views.py`
  already passed `favicon_href` in the render context and is unchanged — the tab
  icon still brands per `FIGRECIPE_FAVICON_COLOR`.

## [0.34.0] - 2026-07-14

### Added
- **`STX-FM019` missing-caption lint** — a figure with no caption forces the
  reader to reconstruct what they are looking at from the axes alone, and a panel
  with no caption of its own leaves a hole in the assembled caption when panels
  are composed. Flags a scope that **builds** a figure and **saves** it with no
  caption anywhere in that scope.

  Conservative by construction, because the obvious implementation is wrong:
  naively flagging every `save(...)` would fire on `stx.io.save(df, "table.csv")`,
  and a table needs no caption. So a scope is only examined when it builds a
  figure, and only figure-shaped saves count — `savefig(...)`, or `save(fig, ...)`
  whose first argument is *named* like a figure. Any of `caption=`,
  `panel_captions=`, `add_figure_caption(...)` or `add_panel_captions(...)`
  satisfies it. Soft (warning), opt out per call site with
  `# stx-allow: STX-FM019`.

### Changed
- **`_quality/_linter_plugin.py` split** — the rule catalogue (a `Rule` literal per
  rule, which grows every time a rule is added) moved to a new
  `_quality/_linter_rules.py`; the plugin file stays the orchestrator that wires
  rules to checkers. Pure extraction: same rules, same call/axes-hint maps, same
  `get_plugin()` shape, verified against the live plugin surface.

## [0.33.0] - 2026-07-14

### Added
- **Per-figure-type annotation hints** (`figrecipe.hints_for`) — a small registry
  answering two questions for a given plot type: *where does a comparison line
  go*, and *which statistical methods are conventional for the kind of data this
  plot shows*.

  ```python
  hint = fr.hints_for("scatter")
  hint.geometry        # ComparisonGeometry.INLINE_TEXT — a bracket has nothing to span
  hint.draws_bracket   # False
  hint.methods         # ["Pearson correlation", "Spearman correlation", ...]
  ```

  Deliberately a skeleton: five entries, each added because a real figure needed
  it. It grows an entry at a time as concrete cases turn up and is **not** a
  pre-populated taxonomy of every plot type.

  Two things it is not:
  - It does not **compute**. Values still come from a producer via `StatResult`;
    this only says where to *draw* the comparison and what is conventional.
  - It does not **enforce**. `methods` is a hint for a human, not a whitelist —
    whether a test suits a figure is a judgement about the *data* (paired?
    normal? how many groups?), which the plot type only hints at. `hints_for`
    returns `None` for an unknown type, meaning "the registry has nothing to
    say", never "this figure is wrong". Nothing in figrecipe rejects a
    `StatResult` because of this table.

## [0.32.1] - 2026-07-14

### Fixed
- **A heatmap no longer loses its tick numbers with no way to get them back.**
  The SCITEX style suppresses axis chrome on `imshow` — correct for a picture,
  where ticks are noise, but the same call also draws heatmaps and spectrograms
  whose x/y axes carry physical meaning (time, frequency) and must stay readable.

  The suppression cleared the ticks with `set_xticks([])` **and**
  `set_xticklabels([])`. The second call was not merely redundant: it pinned a
  `NullFormatter` on the axis, so every tick the caller set *afterwards* rendered
  blank. A `ax.set_xticks([0, 0.5, 1.0])` after the `imshow` therefore produced
  tick marks with no numbers — silently, with no warning, and with no way to
  override it. That contradicts the readable-heatmap rule in figrecipe's own
  six-stat doctrine skill, and it violated the no-silent-fallback rule.

  Suppression now clears tick *locations* only, in both the live wrapper
  (`apply_imshow_axes_visibility`) and the replay finaliser
  (`finalize_imshow_axes`), so it stays reversible: a heatmap author who ticks
  the axes after the `imshow` gets those ticks, live and through
  save → reproduce. Found while building `examples/12_six_stat_annotation.py`,
  whose panel C had to route around it.

## [0.32.0] - 2026-07-14

### Added
- **`figrecipe.StatResult`** — the display-side port for a completed statistical
  test, and the first half of the six-stat doctrine that is *executable* rather
  than merely documented. 0.31.0 shipped the doctrine and a lint for it, but the
  only way to satisfy it was still to hand-type the mathtext
  (`text=r"$\it{N}$=12, $\it{n}$=340, ..."`) — tedious, easy to typo, and
  impossible to verify, since a forgotten field looks exactly like a complete
  one. `StatResult` builds that string instead:

  ```python
  result = fr.StatResult(
      p_value=welch.pvalue, method="Welch's t-test",
      statistic=welch.statistic, statistic_name="t", dof=welch.df,
      effect_size=d, effect_name="d", ci=(0.85, 1.16),
      n=720, n_subjects=12, n_unit="windows", n_subjects_unit="patients",
  )
  ax.add_stat_annotation(0, 1, stat=result, stars=True)
  ```

  figrecipe DISPLAYS statistics; it never computes them. A producer
  (scitex-stats, scipy, a stored results table) fills the fields — via the
  constructor or `StatResult.from_mapping(result_dict)`, the adapter seam that
  accepts the common key spellings and preserves unrecognised keys in `extras`.
  Neither package imports the other; the only coupling is the field names.

  - `.missing_fields()` names the doctrine fields a result cannot render — the
    check the STX-FM017 lint structurally cannot do, since it only sees literal
    strings and skips f-strings.
  - Rendering an incomplete result **warns** (naming the missing fields) rather
    than silently emitting a partial annotation; `require_complete=False` opts
    out when the rest genuinely lives in the caption.
  - Italic symbols, `N`-vs-`n`, Greek statistics (`chi2` → *χ²*), comma-grouped
    sample sizes, and Welch's fractional dof (`694.053` → `t(694.1)`) are all
    handled, so the conventions are automatic instead of remembered.
  - `stars=True` prepends the significance stars — never as a *substitute* for
    the p-value, which is always rendered alongside them.
- **`examples/12_six_stat_annotation.py`** — worked example; every number in the
  rendered figure is computed, none typed.

### Changed
- `ax.add_stat_annotation(...)` accepts `stat=`, `stars=`, `sep=` and
  `precision=`, and defaults to the new `style="six_stat"` when a `stat` is
  supplied (unchanged `style="stars"` behaviour otherwise). Its recording half
  moved to `_wrappers/_stat_annotation.py::record_stat_annotation`, beside the
  drawing code it wraps; a supplied `StatResult` is resolved to plain text
  before recording, so recipes replay without the producer's result object.

## [0.31.0] - 2026-07-13

### Added
- **`comma_format(ax, x=, y=)` / `CommaFormatter`** — thousands-separator tick
  formatter, mirroring the existing `OOMFormatter`/`sci_note` pattern. Exposed
  as `fr.styles.comma_format` and as an `ax.comma_format(...)` method.
- **`ax.stx_annotate_n(x, y, n, ...)`** — sample-size annotation helper. Font
  size comes from the active style, colour defaults to black, and placement
  reuses figrecipe's existing declutter ring-solver + ink-mask renderer for
  overlap avoidance (with a *warned*, never silent, fallback to a fixed offset
  when no clear spot is found).
- **Six-stat annotation doctrine** documented as a new skill leaf
  (`27_six-stat-annotation-doctrine.md`): every statistical annotation carries
  all six of n / CI / method / p / effect / statistic, statistical symbols
  render in italic, and N (subjects) stays distinct from n (windows/trials).
  Every 2D heatmap ships a colorbar with tick labels, a label, and units.
- **Two new soft lint rules** for the above: `STX-FM017` (stats annotation
  missing several of the six required fields) and `STX-FM018` (`imshow` with no
  colorbar in scope). Both are conservative (literal strings only) and honour
  the existing `# stx-allow: STX-<ID>` escape hatch.

### Fixed
- **`/api/files` no longer 500s when a listed file escapes the project root.**
  A symlinked `node_modules/@scitex/ui` made scitex-app's `FileSystemBackend`
  (correctly) raise `ValueError: Path traversal detected`, but the file-tree
  recipe-detection helpers only caught `(OSError, UnicodeDecodeError,
  FileNotFoundError)` — so that one unreadable entry propagated out and took
  down the entire recursive tree. A file the backend refuses to read is now
  simply "not a recipe" and is skipped.
- **`imshow` tick labels survive record → save → load → replay.** Two
  compounding bugs dropped `set_xticks`/`set_xticklabels` on a label-less
  imshow axis: the recorder serialized the caller's raw `range(...)` arg (which
  degraded to the literal string `"range(0, 19)"`), and `finalize_special_plots`
  wiped ticks on any label-less imshow axis with no guard. The recorder now
  reads tick positions back from the live axis, and the finalizer checks for a
  `FixedLocator` before clearing.
- Chat views are imported from scitex-app's **public** `scitex_app.chat` surface
  instead of the private `_chat` module (scitex-app floor raised to `>=0.3.0`).
- CI: the in-SIF scratch `TMPDIR` is now unique per workflow run, so a stale
  directory left by a killed worker can no longer fail the next run's cleanup.

## [0.30.0] - 2026-07-12

### Added
- **`auto_tile_layout(aspects, width_mm, height_mm=None, gap_mm=1.0)`** — bin-packs
  panels (keyed only by their true aspect ratio) into a tight row-list `layout`
  ready for `build_tiled_sources`/`fr.compose`. LPT-greedy shelf partition over
  candidate row-counts, scored against a target `height_mm` when given or to
  minimize wasted canvas area otherwise. Panels are never stretched/upscaled —
  `sizes_mm` always preserves each panel's exact input aspect ratio, by
  construction (shares the row-height formula with `build_tiled_sources`, not a
  separate implementation). Exported as `fr.auto_tile_layout`.
- **`gui` command group**: `open`/`serve`/`status`/`stop`, replacing the flat
  `start-gui` command (kept as a hidden deprecated alias for one cycle).
  `serve` runs the editor server in the foreground; `open` auto-serves a
  detached background instance when none is running, then opens the browser;
  `status`/`stop` work from a fresh shell via a tracked PID/port state file.
  `gui` is a DefaultGroup — a bare `figrecipe gui [SOURCE]` still resolves to
  `gui open`, matching the old flat command's ergonomic, alongside the
  explicit subcommands (required for `scitex-plt`, a console-script alias of
  this same CLI, which invokes `gui serve` directly).
- Consumer console-script branding: `scitex-plt`'s GUI now renders its own
  page title ("SciTeX Plot") and a navy favicon, auto-detected from the
  invoked program name (no fork needed for future aliased consumers).

### Fixed
- **`gui` default port changed 5050 → 31296** (figrecipe's reserved slot in
  the corrected scitex-dev per-package GUI port scheme; 5050 collided live
  with scitex-writer, both defaulting there). `gui serve` now binds the
  requested port or fails loud with an actionable message — it never
  silently drifts to the next free port — and refuses to start a second
  instance when one is already tracked running.

## [0.29.26] - 2026-07-11

### Fixed
- **Audit conformance for the 0.29.25 coverage-shim regression test.** The
  new `tests/integration/test_subprocess_coverage_shim_guard.py` used the
  `monkeypatch` fixture (forbidden as a mock by PA-306) and had a test
  with no explicit assertion / AAA markers, tripping PA-306/STX-TQ001/
  STX-TQ002 (3.11+ CI) and blocking the 0.29.25 release from publishing.
  Rewritten to avoid mocking entirely: the "coverage not installed"
  condition is now a REAL environment (a subprocess launched with `-S`,
  which skips `site` initialization so no site-packages end up on
  `sys.path`), not a monkeypatched import. (0.29.25's coverage-pth fix
  is included here — 0.29.25 never published.)

## [0.29.25] - 2026-07-11

### Fixed
- **Subprocess-coverage `.pth` shim crashed every CLI invocation in venvs without
  `coverage` installed.** `tests/conftest.py::_ensure_subprocess_coverage_shim()`
  writes a `.pth` file that starts coverage tracing in child interpreters. Its
  template had `import os, coverage` at the top level, executed unconditionally
  by `site.py` on *every* interpreter start in that venv — not just test runs.
  Any plain command (e.g. `figrecipe --help`) in a venv where `coverage` wasn't
  installed raised `ModuleNotFoundError` on every invocation, once a prior
  `pytest` run had dropped the shim into site-packages. `coverage` is now
  imported only inside the `COVERAGE_PROCESS_START` conditional. Regression
  test: `tests/integration/test_subprocess_coverage_shim_guard.py`.

## [0.29.24] - 2026-07-11

### Fixed
- **Audit conformance for the 0.29.23 regression-guard test.** The new
  `test_small_embedded_array_stays_inline_and_validates` had no explicit
  `assert` and combined `# Act / Assert` on one line, tripping the
  STX-TQ001/STX-TQ002 audit rules (3.11+ CI) and blocking the 0.29.23
  release from publishing. Split into separate `# Act` / `# Assert`
  markers with an explicit assertion (no `*-not-reproduced*` divergence
  artifact was written). (0.29.23's serializer fix is included here —
  0.29.23 never published.)

## [0.29.23] - 2026-07-11

### Fixed
- **Root-caused the flaky imshow nested/composed round-trip test.** `ax.embed()`
  materializes the source recipe's array data inline (`load_recipe()` sets
  `arg["data"] = arr.tolist()` plus `_source_file`), but the save pipeline
  (`_serializer/_save.py::_process_arrays_for_save` /
  `_process_arrays_with_symlinks`) only ever walked each axes' top-level
  `calls`/`decorations` — never the nested `subpanels` list that
  `ax.embed()`/`ax.inset_axes()` produce. So an embedded source's array data
  (e.g. a 512x512 RGBA `imshow` icon, ~1M scalars) was never re-filed to
  CSV/NPZ; it stayed inline on every save, turning `_convert_numpy_types` +
  `ruamel.yaml.dump` into an O(N) walk over ~1M Python-level scalar nodes —
  a multi-minute, deterministic hang that CI's per-job timeout (or a loaded
  runner) intermittently killed, misread as "flaky." Both serializer
  functions now recurse into `subpanels`; the loader (`_load.py`) resolves
  the same nested file references back into real array data. A missing
  source file now falls back to inline data with a loud warning (was
  previously silent). Re-filing only kicks in above a size floor
  (`_SUBPANEL_FILE_REF_MIN_ELEMENTS = 256`): a smaller sub-panel array stays
  inline, because the reproducer's inset/embed replay path
  (`_reproducer/_replay_insets.py`) resolves a sub-panel's `data` straight
  from the recipe dict rather than through the file-reference loader, so a
  filed reference there isn't (yet) something it understands — filing a
  below-threshold array broke the ordinary small-embed case (a save-time
  reproducibility-validation failure), caught by a regression test before
  shipping. Regression tests: `tests/integration/test_embed_subpanel_data_filing.py`.

## [0.29.21] - 2026-07-09

### Fixed
- **Audit conformance for the 0.29.20 panel-label-weight regression test.** The new
  `tests/integration/test_panel_label_weight_style.py` combined `# Arrange / Act`
  on one line, tripping the STX-TQ002 AAA-marker audit rule (which runs only on the
  3.13 CI SIF) and blocking the 0.29.20 release from publishing. Split into separate
  `# Arrange` / `# Act` / `# Assert` markers. (0.29.20's panel-label-weight change is
  included here — 0.29.20 never published.)

## [0.29.20] - 2026-07-09

### Changed
- **Panel-label font WEIGHT is now a style-owned field** (`fonts.panel_label_weight`
  in SCITEX, default `bold`), matching how panel-label size (`panel_label_pt`) and
  family are already style-owned — "the style owns the field, not a code default".
  `fig.add_panel_labels()` resolves `fontweight` from the active style when the
  caller passes none, with `'bold'` only the ultimate fallback for styles without
  the field. Rendered output is unchanged (labels already rendered bold); the
  weight is simply now driven by the style rather than a hardcoded literal.

## [0.29.19] - 2026-07-09

### Fixed
- **Serializing a figure record no longer destroys its in-memory data** (root
  cause of the flaky imshow nested / compose-of-composed round-trip failure).
  `CallRecord.to_dict()` returned its `args`/`kwargs` **by reference**, and the
  save pipeline (`_process_arrays_for_save`) pops `_array` and rewrites `data`
  on those dicts in place — so the first save mutated the *live* record,
  stripping each arg's `_array`. A second save/compose of the same live record
  then emitted a data reference with no CSV written behind it, and reproduce
  raised `FileNotFoundError: <name>_data/<id>_x.csv` (intermittently on py3.11
  in CI, deterministically for any double-serialize). `to_dict()` now returns a
  shallow-copied snapshot of `args`/`kwargs`, so the save pipeline mutates only
  the snapshot; the `_array` values are shared by reference (not deep-copied, so
  file-based storage is unaffected). Regression tests: `to_dict` non-aliasing
  (recorder) + save-same-figure-twice writes data files both times (serializer).

## [0.29.18] - 2026-07-09

### Added
- **Color-collision detection (save-time, always-on).** A new perceptual
  color check flags two data series a reader must tell apart (both carrying a
  real legend label) drawn in colors so close they are indistinguishable —
  even when the shapes never geometrically overlap. Per data axes, every pair
  of labelled series is compared in CIELAB space (`ΔE*76`); pairs below a
  conservative just-noticeable threshold (default `ΔE 5.0`) surface through the
  existing `run_overlap_check` save-time warning. Scope guards keep it quiet on
  legitimate figures: only labelled series are compared, same-label series (one
  logical series in parts) are exempt, colormapped scatters (intentional
  gradients) are skipped, and colors are only compared within a single axes
  (cross-panel color reuse is fine). Lives in `figrecipe._quality._color_collision`
  (`detect_color_collisions`, `delta_e76`); `Conflict` gains a `kind` field
  (`"overlap"` | `"color"`).

## [0.29.9] - 2026-06-28

### Fixed
- **Auto panel labels no longer overlap the axes title.** `fr.subplots(...,
  panel_labels=True)` adds the (A)/(B)/(C)/(D) labels at construction time —
  before titles exist — so a fixed `y=1.05` offset landed the label on a title
  set later via `set_xyt`. Labels are now lifted clear of the title at save
  time: a title-aware label sits just above the title (scaled by the title
  height), while an axes with no title keeps the default placement (back-compat),
  and an explicit user `offset` is honored verbatim.
- **`imshow` honors an explicitly-passed `aspect` (e.g. `"auto"`).** The imshow
  styler now distinguishes "caller passed no aspect" (defaults to the style's
  `"equal"`) from an explicit aspect, so `ax.imshow(..., aspect="auto")` is never
  silently coerced back to `"equal"` by the styler. (Note: for a square heatmap
  filling square mm axes, also use a dedicated colorbar axes — e.g.
  `make_axes_locatable(...).append_axes(...)` — so the colorbar doesn't shrink
  the host axes off-square.)
- **Recipe save no longer crashes on numpy-scalar labels/values.** A numpy
  scalar reaching the recipe serializer (most commonly `np.str_` from a
  DataFrame column, but also `np.complex*`, `np.datetime64`, etc.) was handed
  straight to the YAML representer and raised
  `RepresenterError: cannot represent np.str_('…')`. The numpy→native coercion
  now has an `np.generic` catch-all (`.item()`) so any numpy scalar normalises to
  its native Python type before serialization. (Previously only `np.ndarray`/
  `np.integer`/`np.floating`/`np.bool_` were handled.)

## [0.29.8] - 2026-06-28

### Fixed
- **Justified captions no longer stretch sparse lines into huge gaps.** With
  `align="justify"` (the default), a line is now only stretched edge-to-edge
  when its words already fill at least 60% of the available width; a sparser
  line (few words on a wide figure) is left-aligned instead of having its
  inter-word spaces blown up to several times normal. Full lines stay flush
  left-and-right (the caption body matches the panel width), only the sparse and
  last lines ragged-right. Adds test coverage for `align="center"`/`"left"` and
  `position="top"`.
- **Auto panel labels (A)/(B) now render at the correct size and font.**
  `fig.add_panel_labels()` (used by `fr.subplots(..., panel_labels=True)`) read
  the plot-title size (`title_pt`, 8pt) instead of the panel-label convention
  (`panel_label_pt`, 10pt), and inherited a generic `sans-serif` family rather
  than the style's explicitly-resolved family — so the labels came out the wrong
  size and in a different face from the axis labels/ticks. They now use
  `panel_label_pt` (10pt bold in SCITEX) and the same resolved family as the
  body (Arial, or its installed fallback), so labels match the rest of the
  figure.

## [0.29.7] - 2026-06-28

### Fixed
- **In-image captions never overlap the axes anymore.** `add_figure_caption`
  is now ADDITIVE: instead of reserving space by shrinking the axes (the old
  fixed `subplots_adjust(bottom=0.15)` + per-axes `set_position`, which let a
  multi-line caption grow into the x/ylabels on mm-precise figures), it GROWS
  the figure by a measured caption band and keeps the axes at their EXACT mm
  size and position. The band height is derived from the wrapped line count and
  font size; the axes are pinned across the figrecipe constrained-layout engine
  so they never move. Applies to single figures **and** composed figures
  (`fr.compose(caption=...)`), whose per-panel `(A)/(B)` labels are re-placed
  against the post-band panel positions.

### Added
- **Justified in-image captions.** `add_figure_caption(..., align=...)` accepts
  `"justify"` (default — full-width lines, last line left-aligned), `"center"`,
  and `"left"`, plus a `pad_mm` knob for the band gap. In-image captions are for
  casual researcher communication / reports / grant figures; the manuscript path
  is unchanged (the `.tex` caption sidecar / manuscript mode). The band and
  justified word fragments round-trip faithfully through `save`→`reproduce`.

## [0.29.6] - 2026-06-28

### Added
- **Machine-readable layout introspection** (`figrecipe.empty_cells`,
  `figrecipe.layout_report`) — the agent-facing foundation for tight,
  empty-cell-free page packing. `empty_cells(layout, sources)` returns the blank
  `(row, col)` positions of a grid (fast path); `layout_report(fig)` returns a
  native-float report `{mode, canvas_mm, panels[...mm/frac/aspect],
  empty_regions[maximal blank rectangles], coverage_frac}` with a top-left
  origin. Panels are reported at their measured millimetre sizes so a caller can
  re-plot at 1:1 — figrecipe never stretches a panel to fill space.
- **Compose-time under-fill warning** — composing an under-filled grid now emits
  a `UserWarning` naming the empty cells, so blank page space is caught at build
  time rather than discovered in the PDF.
- **Figure-making skill** (`_skills/figrecipe/26_tight-layout-and-page-filling.md`)
  capturing the tight-layout / page-filling know-how, indexed in `SKILL.md`.

## [0.29.5] - 2026-06-27

### Fixed
- **Tick record/replay faithfulness safeguards.** A pre-0.29.3 bug could
  serialize `set_xticks` POSITIONS with a different count than the labels (e.g.
  `[8,16,24]` written as `[0,1]`), so reproducing such a recipe raised
  "FixedLocator locations (N) does not match the number of labels (M)" and the
  axis rendered garbled. Current figrecipe already records ticks faithfully;
  these are guards so it can never silently regress:
  - **Reproduce-side heal**: loading a recipe whose tick positions/labels counts
    diverge now truncates/pins to the common length and WARNS loudly instead of
    hard-failing — legacy recipes render rather than crash.
  - **Record-time fail-loud guard** (`FR-FAITHFUL-TICKS`): a `set_xticks`/
    `set_yticks` op whose serialized positions count != labels count raises at
    save, so a mismatched (unreproducible) recipe is never shipped.
  - Regression tests lock faithful `set_xticks([8,16,24], labels=...)` round-trip.

## [0.29.4] - 2026-06-27

### Added
- **Caption validation FR-CAP-001: `\footnote` in a caption now errors loud.**
  figrecipe owns captions canonically, so it rejects caption text containing the
  `\footnote` command (and the `\footnotemark`/`\footnotetext` family) — which
  breaks LaTeX in spanning floats (`figure*`): `\caption@ydblarg` "extra }" + a
  runaway `\@xfootnote`. Checked at input (`add_figure_caption`, `compose`
  `caption=`/`panel_captions=`) and at the save/`.tex`-emit output (naming the
  file + which caption/panel). Raises `figrecipe._captions.FootnoteInCaptionError`
  (a `ValueError`). Inline the footnote text into the caption instead. This is
  figrecipe's own independent rule (scitex-writer enforces its own on the
  manuscript-LaTeX side).

## [0.29.3] - 2026-06-26

### Added
- **Composed figures now carry their source panels' captions forward.**
  `compose()` pulls each source panel's own `record.caption`, prefixes its
  `(A)/(B)/...` label, and assembles them into the composed figure's
  `figure.panel_captions` when the caller passes no explicit `panel_captions`
  (grid mode always; mm/tiled when each source contributes one axes). Closes
  the gap where composed figures silently dropped panel captions — the same
  defect class as the composed-colorbar drop. Caller-supplied `panel_captions`
  still take precedence.
- **Writer-compatible caption-only `.tex` sidecar.** Saving a recipe that
  carries caption text now emits `<stem>.tex` next to the `.png`/`.yaml`,
  derived from the canonical `record.caption` (+ folded per-panel captions).
  It is a bare `\caption{...}\label{fig:<stem>}` fragment with NO
  `\begin{figure}` wrapper, so it `\input`s directly inside a manuscript's own
  float without nesting figure environments. New `format_caption_only_tex()`.
- **Manuscript mode** (`fr.set_manuscript_mode()`, `fr.manuscript_mode()`
  context manager, or `FIGRECIPE_MANUSCRIPT_MODE=1`). When active, captions are
  recorded canonically (`metadata.caption`) and the `.tex` sidecar is still
  emitted, but the caption is NOT drawn onto the canvas — so a manuscript build
  doesn't double-render the caption (baked pixels + LaTeX `\caption`).

## [0.29.2] - 2026-06-25

### Performance
- **`import figrecipe` no longer pays the `.env` walk-up cost up front
  (audit-cli §10).** The eager `scitex_config` import + `load_dotenv(walk_up=True)`
  is deferred to first public-API use: importing `scitex_config` pulls in
  `importlib.metadata`, and the parent-dir `.env` walk does many filesystem stat
  calls that, on a network filesystem (Spartan gpfs), dominate import startup and
  tripped the §10 import-speed audit. A bare `import figrecipe` that never touches
  the public API now performs no `.env` walk; any real use loads it once before
  the first API call. **Behavior note:** `.env` is loaded on first figrecipe API
  use rather than at `import figrecipe` time.

### Note
- Also carries the 0.29.1 colorbar round-trip fix below, which never reached PyPI
  (its release run was blocked by this same §10 audit gate).

## [0.29.1] - 2026-06-25

### Fixed
- **Manual `plt.colorbar`/`fig.colorbar` calls now survive the recipe
  round-trip.** Colorbars added via the manual matplotlib API (rather than
  figrecipe's wrappers) were not recorded, so `reproduce` dropped them.
  The recorder now captures these calls and the reproducer replays them,
  keeping the colorbar (and its mappable spec, clim, and axes geometry)
  faithful through record → save → reproduce.

## [0.28.20] - 2026-06-04

### Fixed
- **`tests/integration/test_entry_points.py` PA-307 TQ006 + TQ007.**
  v0.28.19 shipped the entry-point regression-guard test with a
  parametrized body containing a top-level `if`/`else` for the
  `<module>:<attr>` splitting (TQ006) and multiple assertions disguised
  by the same `if` branches (TQ007). v0.28.19 release CI's audit-all
  gate caught it (no broken wheel reached PyPI). Refactor: extract the
  value-splitting into a `_resolve(value)` helper so the test body has
  no `if` and exactly one `assert`. Behaviour unchanged.

## [0.28.19] - 2026-06-04

### Added
- **Module-rename back-compat via `figrecipe._compat` (operator direct via
  Telegram).** The #141 topical refactor moved four private modules into
  `figrecipe._quality.*`. Per the YAGNI grep the ecosystem had zero
  runtime consumers of the old paths, but the operator asked for uniform
  scitex-compat-style deprecation messaging when *any* code touches a
  moved path. New `figrecipe._compat._module_aliases` registers
  transparent `sys.modules` aliases at the old paths so legacy imports
  still resolve AND emit a single-fire `DeprecationWarning` pointing at
  the new path. No flat shim files at the package root (PS-108b
  threshold unaffected).

  Aliases installed (eagerly, from `figrecipe.__init__`):
  - `figrecipe._validator`              → `figrecipe._quality._validator`
  - `figrecipe._linter_plugin`          → `figrecipe._quality._linter_plugin`
  - `figrecipe._axis_alignment_checker` → `figrecipe._quality._axis_alignment_checker`
  - `figrecipe._axis_range_alignment`   → `figrecipe._quality._axis_range_alignment`

- **Entry-point regression guard (lead msg b4e3dc7e).** New parametrized
  smoke test (`tests/figrecipe/test__entry_points.py`) parses every
  `[project.entry-points.*]` group in `pyproject.toml` and asserts each
  `<module>:<attr>` value resolves to a real importable attribute.
  Catches the "moved module + stale entry-point string + aggregator
  silent-skip" failure class generically — new entry points + future
  moves are covered with zero extra test maintenance.

## [0.28.18] - 2026-06-03

### Fixed
- **`Diagram.render(ax)` recipe-recording silently no-op'd because the
  relative import was one dot too shallow (#144 regression).** The hook
  added in #144 to record a `function="diagram"` `CallRecord` on the
  recording axes used `from .._wrappers._axes_diagram import
  _record_diagram_call`. From `src/figrecipe/_diagram/_diagram/_core.py`,
  `..` resolves to `figrecipe._diagram`, NOT `figrecipe`, so the import
  raised `ImportError` (`figrecipe._diagram._wrappers` doesn't exist).
  The defensive `except Exception` then swallowed it silently, so
  `Diagram.render(ax)` "succeeded" but produced **zero** recipe entries
  — exactly the original #139 symptom this PR was supposed to fix.
  v0.28.15/16/17 all shipped this regression; v0.28.15 was caught by the
  release CI on a *different* import bug, v0.28.16 on a fictional test
  kwarg, and **v0.28.17 was caught by the release CI on THIS bug**
  (`assert 0 == 1` in the recording-hook smoke test). No broken wheel
  ever reached PyPI in any of the three attempts.
  Fix: `from ..._wrappers._axes_diagram` (three dots, hitting
  `figrecipe._wrappers`). Promoted the `ImportError` branch to
  `logger.error` so any future "did this hook actually run" silent
  regression is LOUD — the catch-all `Exception` branch stays so the
  recording never breaks the render itself.

## [0.28.17] - 2026-06-03

### Fixed
- **`tests/figrecipe/_diagram/_diagram/test__core_render_records.py` used
  a fictional `figsize_mm` kwarg on `fr.subplots`.** The #144 / #145 test
  scaffolding copied the API shape from the issue #139 reproduction body
  literally, but `fr.subplots` takes per-axes sizing as
  `axes_width_mm` / `axes_height_mm` — there is no `figsize_mm`
  parameter. v0.28.16's release CI test-matrix surfaced this
  (`AttributeError: Figure.set() got an unexpected keyword argument
  'figsize_mm'`), correctly skipped build/publish/release, so **no
  broken wheel reached PyPI**. Fixed the test helper; behaviour
  unchanged everywhere else.

## [0.28.16] - 2026-06-03

### Fixed
- **`_quality/_validator.py` sibling-relative imports broken by the #141
  topical move.** When `_validator.py` moved from `figrecipe/` into
  `figrecipe/_quality/`, two of its internal lazy imports —
  `from ._reproducer import reproduce` and
  `from ._utils._image_diff import compare_images` — kept the single-dot
  form, so at runtime they resolved to non-existent
  `figrecipe._quality._reproducer` / `figrecipe._quality._utils`. v0.28.15
  shipped this regression and `fr.save(..., validate=True)` raised
  `ModuleNotFoundError` on the validate path (caught by the release CI's
  test-matrix — release publish was skipped, no broken wheel hit PyPI).
  Bump both imports to `from .._reproducer` / `from .._utils._image_diff`
  to point at the actual sibling packages of `figrecipe/`, not of
  `figrecipe/_quality/`. Adds an inline comment so the next move catches
  it. The rename-symbols pass at #141 only rewrote OUTSIDE-pointing
  references; this PR closes the inside-pointing gap.

## [0.28.15] - 2026-06-03

### Added
- **`fr.nice_lim(data, lower=0.0, round_to=None)` — tick-friendly axis limit
  helper (closes #140, PR #146).** Snaps an axis limit to a "round" boundary
  above (and optionally below) the data extent so the right (or top) spine
  doesn't get its own tick label. `round_to=None` auto-picks the data's
  order of magnitude. `lower=None` snaps the left edge down to a round
  boundary below `data.min()` (negative-friendly). Edge cases handled:
  empty input, all-NaN, `data.max() == 0`, exact round-boundary `data.max()`
  (lifted one step), `round_to <= 0` raises `ValueError`. Exposed via
  PEP-562 lazy-attr so `import figrecipe as fr; fr.nice_lim(...)` works at
  zero matplotlib-import cost on plain `import figrecipe`.

### Changed
- **`fr.compose()` default `gap_mm=2` (was 5) + panel-label fontsize from
  `SCITEX_STYLE.yaml` (PR #138).** Multi-panel mm-based layouts looked too
  sparse at 5 mm; 2 mm gives the close-pack default users expect. Explicit
  `gap_mm=...` callers unaffected. `_add_panel_labels_{grid,mm}` now read
  `fontsize` from a `_panel_label_fontsize()` helper that consults
  `SCITEX_STYLE.yaml`'s new `panel_label_pt` key (default 10 — Nature-style
  panel label convention).
- **Topical refactor: four quality-gate modules grouped into
  `src/figrecipe/_quality/` (PR #141).** `_axis_alignment_checker`,
  `_axis_range_alignment`, `_linter_plugin`, `_validator` moved under
  `_quality/` per the audit-all `PS-108b` recommendation (flat-file count
  16 → 14, well under threshold). All import paths updated via
  `scitex-dev rename-symbols --regex` (3 passes, 9 files, 11 substitutions,
  0 collisions). Public surface (`figrecipe.fr.*`) unaffected — moved
  modules were private (underscore-prefixed) throughout. Test mirror
  created at `tests/figrecipe/_quality/` (PR #142).

### Fixed
- **`Diagram.render(ax)` now emits a recipe `CallRecord` so
  `fr.save(fig, validate=True)` round-trips cleanly on figures containing
  a `figrecipe.diagram.Diagram` panel (closes #139, PR #144).** Previously,
  the direct-render path bypassed the recipe-recording mechanism that the
  `ax.diagram(...)` wrapper path uses, so the reproducer rendered an empty
  panel where the diagram should be → MSE > 100 → validation raised. Round
  trip is figrecipe's core concept. Single-call high-level recording via
  the existing `_record_diagram_call` helper; the replay side
  (`_reproducer/_replay_diagram.py`) was already in place.
- **Test-quality fix-forwards** for #144 and #146: split combined
  `# Act / Assert` markers and multi-assert tests into AAA-marked
  one-assertion siblings per STX-TQ002 / STX-TQ007 (#145, #147).

## [0.28.14] - 2026-06-02

### Added
- **STX-FIG001 `axis-range-alignment` static lint rule** (#136). AST checker that fires when two or more subplots on the same figure carry explicit literal `set_xlim` / `set_ylim` calls with disagreeing tuples — mismatched ranges destroy the visual comparison the subplots are presumably trying to make (scientific-figure standards rule #4). Severity WARNING; opt-out via `# stx-allow: STX-FIG001`. Covers the literal-mismatch case only.
- **`axis_range_alignment` runtime validator** (#137). Fires at savefig time, walks `fig.axes`, groups peers by inferred shared quantity (matching xlabel/ylabel or same gridspec row/col), warns when `get_xlim`/`get_ylim` disagree above tolerance. Honors matplotlib `sharex`/`sharey`, twin axes, and a `fig._figrecipe_allow_axis_mismatch` opt-out sentinel. Default `validate_error_level="warning"` per issue #134 preference. Covers the dominant autoscale-with-different-data case that the static checker provably cannot detect.

## [0.28.9] - 2026-05-16

### Fixed
- **Defensive import of `scitex_dev._branding`** in `_wrappers/_axes_scitex.py`. The branding-registry refactor (a78434c) hard-imported `scitex_dev._branding`, but that module lives only on scitex-dev's develop branch and is not in the PyPI v0.11.16 wheel — CI installed the PyPI version and crashed at import time with `ModuleNotFoundError`, blocking every job. Wrap the import + alias registration in a `try/except ModuleNotFoundError` so figrecipe installs cleanly against any scitex-dev>=0.11.7 while the registry rolls out across the ecosystem. Mirrors socialia's commit 5640a56.
- **Subprocess test PYTHONPATH** in `tests/figrecipe/test__env_runtime_respect.py::test_import_in_subprocess_with_no_dotenv_succeeds`. Explicitly inject `<repo>/src` so the test does not depend on the editable-install `.pth` file resolving correctly under an overridden `HOME`.

## [0.25.0] - 2026-02-16

### Added
- **Diagram element editor** - Edit box colors, styles, and titles directly in the GUI editor
- **Diagram hitmap** - Pixel-perfect click detection for diagram boxes, containers, and arrows
- **Bullet point support** - BoxSpec now supports bullet styles (circle, dash, arrow)

### Changed
- **Emphasis resolves to explicit colors** - `add_box()`/`add_container()` now store resolved hex colors instead of deferring to render time
- **Complete schematic→diagram rename** - All variable names, function names, and docstrings updated (210 occurrences); example output dirs and sphinx docs renamed
- **Serializer refactored** - `_serializer.py` split into `_serializer/` package
- **Diagram render/IO extraction** - `render_to_file()` moved to `_io.py`, `draw_all_elements()` to `_render.py`

### Fixed
- **Editor color picker** - Shows actual box colors instead of #cccccc fallback
- **Text click in diagram boxes** - Clicking text now activates the Element tab
- **Ruff lint errors** - Fixed F821, E731, F841 across diagram module

## [0.24.1] - 2026-02-14

### Changed
- **Schematic -> Diagram rename** - Complete rename across codebase: examples, docs, wrappers, reproducer
- **Module reorganization** - `_recorder.py` -> `_recorder/` package, `_graph.py` -> `_graph/` package, graphviz/mermaid backends moved into `_diagram/`
- **HPC test infrastructure** - Async sbatch support with `--watch`/`--poll`/`--result` modes

### Fixed
- **OOM in parallel tests** - Added `plt.close('all')` conftest fixture for pytest-xdist workers
- **Gallery CI** - Added missing joblib dependency
- **Pre-commit speed** - Use pytest-testmon for incremental testing on commit

## [0.24.0] - 2026-02-13

### Changed
- **CSS flexbox layout** - `auto_layout()` now supports CSS flexbox-like container nesting with `direction`, `gap_mm`, `padding_mm`
- **Auto-height containers** - Containers auto-calculate height from children when `height_mm` not specified
- **Overlap resolution** - Extracted overlap detection to `_overlap.py` module

## [0.23.0] - 2026-02-08

### Added
- **Diagram validation pipeline** - R1-R8 validation rules with _FAILED figure saving for inspection
- **Style anatomy documentation** - Comprehensive style anatomy figure with pie chart

### Changed
- **Diagram API standardized** - `add_box()` and `add_container()` now use flat `x_mm`, `y_mm`, `width_mm`, `height_mm` params (replaces `position_mm`/`size_mm` tuples)

## [0.22.0] - 2026-02-07

### Added
- **Box-and-arrow diagrams** - New `fr.Diagram` class for publication-quality diagrams with mm-based positioning
- **Diagram auto-layout** - `auto_layout(layout="lr"|"tb")` for automatic box positioning
- **Container support** - Group boxes with `add_container()` for hierarchical diagrams

### Changed
- **README rewritten** - Collapsible sections, three APIs (Python/CLI/MCP), style granularity figure
- **Examples reorganized** - Converted all to `@stx.session`, numbered prefixes

## [0.21.0] - 2026-02-05

### Added
- **Read the Docs** - Sphinx documentation with quickstart, gallery, style reference, CLI reference
- **Bundle format** - Layered ZIP bundles with spec.json, style.json, data.csv, exports/

### Changed
- **API renamed** - `smart_align` → `align_smart`, `edit` → `gui`
- **CLI renamed** - `mcp run` → `mcp start`, `edit` → `gui`, separated `diff` and `hitmap` commands

## [0.20.0] - 2026-02-03

### Added
- **`list-python-apis` CLI command** - Show full API tree with signatures
- **Enhanced MCP tools** - `plt_` prefix for figure tools, better categorization
- **CLI UX improvements** - Categorized help, explicit edit command

## [0.19.0] - 2026-02-02

### Changed
- **API minimized** - Reduced public API surface for cleaner user experience
- **Reproduction fidelity improved** - Better accuracy in figure reproduction

## [0.18.0] - 2026-01-30

### Added
- **Concept diagram example** - FigRecipe concept diagram with pure matplotlib
- **Editor improvements** - Figure element given lowest selection priority

## [0.17.0] - 2026-01-25

### Added
- **Diagram module** - Mermaid and Graphviz output support via `fr.Diagram`

## [0.16.2] - 2026-01-20

### Fixed
- **Compose mm-based positioning** - Free-form `canvas_size_mm` and `xy_mm`/`size_mm` placement (#74, #77)
- **Compose raw images** - Support raw image files as composition sources (#75, #76)

## [0.16.1] - 2026-01-18

### Fixed
- **Editor boxplot colors** - Show box colors in Element panel (#60)
- **Pixel-perfect hit detection** - Correct DPI scaling in coordinate transformation (#59, #61)

## [0.16.0] - 2026-01-16

### Added
- **Specialized plot types** - New plot styling utilities and axis helpers (#69, #70, #72)
- **Scientific captions** - Caption system for publications (#71)
- **Configurable branding** - White-label integration via `FIGRECIPE_BRAND` env var

## [0.15.0] - 2026-01-14

### Added
- **MCP server** - Declarative plot API for AI-assisted figure creation
- **CSV column support** - Read data directly from CSV files in plot specs
- **Shell tab completion** - `figrecipe completion` command
- **`--help-recursive`** - Show all subcommands help at once

### Fixed
- **YAML parsing** - Switch from pyyaml to ruamel.yaml

## [0.14.0] - 2026-01-13

### Added
- **Unified save API** - `fr.save()` and `fig.savefig()` now have identical parameters and defaults
- **facecolor parameter** - New `facecolor` parameter for saving figures with custom background colors (Issue #62)
- **Editor layer_index support** - Multi-layer plots now track layer indices for accurate element selection
- **Color picker for elements** - Editor now supports color picking from plot elements

### Changed
- **BREAKING: `fig.savefig()` defaults** - Now defaults to `validate=True` (was `False`) and `save_recipe=True`
- **Improved hitmap detection** - Better element detection in the interactive editor

## [0.13.0] - 2026-01-12

### Fixed
- **Editor drag overlay coordinate alignment** - Fixed overlay positioning at different zoom levels by using natural image dimensions instead of CSS-scaled dimensions

## [0.12.0] - 2026-01-12

### Added
- **Symlink support for composed figures** - Composed figures now create symlinks to original data files instead of copying, reducing disk usage and preserving data provenance
- **Demo workflow** - New `make demo-plot-all` and `make demo-composition` targets for generating and composing all 47 plot type demos

### Fixed
- **Auto-crop with constrained_layout** - Fixed Issue #41 where `constrained_layout=True` disabled mm_layout and auto-crop functionality
- **fig.savefig() consistency** - `fig.savefig()` now behaves the same as `fr.save()` with auto-crop and mm_layout support (Issue #42)
- **SCITEX error bar styling** - Bar plots with `yerr` now correctly use 0.2mm linewidth for error bars

## [0.11.0] - 2026-01-11

### Added
- **Auto-crop with bbox adjustment** - Save images with automatic cropping while preserving correct axes bounding box coordinates for GUI alignment/snap functionality
- **crop_info and bbox support** - Recipe records now store crop information and axes bounding boxes for post-crop coordinate mapping
- **Graph plotter** - New network visualization demo using networkx (`plot_graph.py`)
- **Demo scripts** - Added `demo_editor.py` and `demo_all_plots.py` for demonstrations
- **crop_margin_mm parameter** - Explicit cropping margin control in `fr.save()`

### Changed
- **mm-based layout** - Margins now represent final output margins (after auto-crop) rather than internal padding
- **run_all_demos()** - Updated to use `fr.save()` for proper mm layout and auto-cropping

### Fixed
- **Barplot edge styling** - Bar edges now properly styled with black borders at save time (was previously applied before bars existed)
- **Style dict loading** - Fixed `finalize_special_plots()` to use correctly flattened style dict
- **CSV format** - Removed dtype header from CSV files for cleaner import into external tools (Excel, SigmaPlot, etc.)

## [0.10.0] - 2026-01-11

### Added
- **Graph visualization** - NetworkX graph support with `ax.graph(G)` method
- **Graph presets** - Built-in styles: `social`, `hierarchy`, `flow`, `minimal`
- **Node styling** - Size/color mapping from node attributes (e.g., `node_size="degree"`)
- **Interactive graphs** - Export to interactive HTML via pyvis integration
- **Label options** - `labels=True`, `labels="attribute"`, or `labels={dict}` for node labels

### Changed
- **Simplified API** - Reduced public exports from ~50 to 21 items for cleaner interface
- **Code organization** - Split large modules into focused files for maintainability
  - `_axes.py` → extracted `_axes_graph.py` (graph visualization)
  - `_core.py` → extracted `_reconstruct.py`, `_replay_graph.py`
- **CSV storage** - Always use CSV format for data storage (INLINE_THRESHOLD=0)

### Fixed
- **Editor reliability** - Improved demo recorder stability

## [0.9.1] - 2026-01-01

### Changed
- **README redesign** - Improved messaging with "Why", "Who", and "Philosophy" sections
- **Demo image** - Higher resolution GUI editor screenshot

## [0.9.0] - 2026-01-01

### Added
- **Desktop mode** - Native window support via pywebview (`fr.edit(desktop=True)`)
- **Tri-directional pane sync** - Canvas, datatable, and properties panels now synchronize bidirectionally
- **Datatable direct editing** - Excel-like cell editing with keyboard navigation (Ctrl+C/V/X, arrow keys)
- **Panel drag dual overlay** - Shows both axis edge (orange) and panel bbox (blue) during drag
- **Data cell highlighting** - Datatable highlights entire columns (headers + data rows) for selected elements
- **Figure caption section** - Edit figure caption directly in the editor
- **`fr.load()` alias** - Shorthand for `fr.reproduce()` for loading recipes
- **Directory save support** - Save figures to directories with `fr.save(fig, "path/to/dir/")`
- **ZIP bundle save** - Save complete figure bundles as `.zip` files
- **TIF/TIFF format** - Added TIF format support for image exports
- **Debug mode** - `fr.edit(debug=True)` shows server timestamp and detailed logs

### Changed
- **Panel bbox computation** - Now uses `ax.get_tightbbox()` for accurate bounds
- **Pre-commit speed** - Parallel pytest execution for faster commits
- **Server timestamp** - Hidden by default, shown only in debug mode

### Fixed
- **Pane sync matching** - Improved element-to-tab matching in tri-directional sync
- **Light mode visibility** - Column labels now visible when highlighted in light mode
- **Panel selection** - Panel/axes selections no longer overwrite element highlighting

## [0.8.1] - 2025-12-28

### Added
- **GUI PORT configuration** - `make gui PORT=5051` to specify custom port (default: 5050)
- **Click sound effects** - Browser demo recordings now include click sounds
- **Narration utilities export** - `extract_captions_from_script`, `add_narration_to_video` in browser module

### Changed
- **Demo recording improvements** - Color change and panel drag demos with better cursor synchronization
- **Video trimming margins** - Adjusted trim margins for cleaner demo output (1.5s start, 1s end)
- **Narration settings** - Lower BGM volume (0.08), longer fade-out (2s)

## [0.8.0] - 2025-12-27

### Added
- **Statistical annotations** - `fr.stats.add_significance()` for adding p-value annotations
- **p-value formatting** - `p_to_stars()` converts p-values to significance stars (*, **, ***, n.s.)
- **Smart alignment** - `fr.composition.smart_align()` for automatic panel alignment with asymmetric margins

### Fixed
- **Stats test assertions** - Correct n.s. assertion in p_to_stars test
- **Composition margins** - Use asymmetric margin variables in smart_align

## [0.7.6] - 2025-12-27

### Added
- **Demo movie infrastructure** - Automated recording and processing of demo videos
- **Full HD recording** - 1920x1080 resolution for demo videos
- **Timing metadata** - Automatic `.timing.json` generation for precise TTS sync
- **Parallel processing** - `process_all_demos.py` with `--workers` option
- **TTS integration** - ElevenLabs with gTTS fallback for narration
- **BGM support** - Background music with fade in/out effects

### Changed
- **README improvements** - Collapsible sections, enhanced readability

## [0.7.5] - 2025-12-25

### Added
- **Panel snapping** - Snap to grid (5mm), panel edges, and centers during drag
- **Magnetic attraction** - Panels slow down and "stick" as they approach snap targets
- **Visual alignment guides** - Orange/purple lines with opacity indicating proximity
- **Alt+Drag fine control** - Hold Alt to disable snapping for precise positioning

## [0.7.4] - 2025-12-25

### Added
- **Click priority z-index** - Scatter/legend have highest click priority, axes lowest
- **Legend drag-to-move** - Drag legends to reposition with x,y coordinates
- **Expanded panel bounds** - Panel drag includes title/label areas (15mm left, 8mm top, 12mm bottom margins)

### Fixed
- **Coordinate precision** - Legend drag uses upper-left corner for precise bbox_to_anchor positioning
- **Demo plot legend** - Added legend to plot demo for testing

## [0.7.3] - 2025-12-25

### Added
- **Panel drag-to-move** - Drag panels directly without modifier keys
- **mm coordinates** - Panel positions use mm units with upper-left origin
- **Restore positions** - Restore button now restores original panel coordinates
- **Server timestamp** - Debug timestamp visible in editor header

### Fixed
- **Container ID fix** - Fixed drag initialization (preview-container → zoom-container)
- **Null overlay check** - Added safety checks for drag overlay element

## [0.7.2] - 2025-12-25

### Added
- **Panel position editing** - View and edit panel positions numerically

## [0.7.1] - 2025-12-24

### Added
- **Panel selection** - Click to select panels in figure editor

## [0.7.0] - 2025-12-24

### Added
- **Hitmap improvements** - Enhanced element hit detection

## [0.6.0] - 2025-12-23

### Added
- **`ax.joyplot()`** - Ridgeline/joyplot visualization with KDE-based density estimation
- **`ax.swarmplot()`** - Beeswarm plot with non-overlapping point positioning
- **Theme switching** - Switch between SCITEX/MATPLOTLIB presets with live preview in editor
- **Theme CRUD** - View theme content, download as YAML, copy to clipboard
- **Legend controls** - Show/hide toggle, location dropdown, xy coordinate positioning
- **scipy dependency** - Added scipy>=1.7.0 for joyplot KDE computation

### Changed
- **Editor layout** - Moved axes size (width_mm, height_mm) from Figure tab to Axis tab

### Fixed
- **Tick direction validation** - Empty tick direction values no longer cause errors
- **Theme CommentedMap handling** - Fixed TypeError when switching themes with ruamel.yaml

## [0.5.1] - 2025-12-22

### Fixed
- **Dark theme colors** - Fixed typo in SCITEX preset: text/spine/tick now all use "#d4d4d4"
- **GitHub Actions CI** - Added automated testing workflow for Python 3.9-3.12

### Added
- **Example outputs** - Added `outputs/notebook/` with pre-generated example figures
- **Style presets tracked** - SCITEX.yaml and MATPLOTLIB.yaml now tracked in repo

## [0.5.0] - 2025-12-22

### Added
- **`fr.crop()`** - Crop images to content with mm-based margins
- **`validate_error_level` parameter** - Configurable validation handling:
  - `"error"` (default): Raise ValueError on validation failure
  - `"warning"`: Print warning but continue
  - `"debug"`: Silent, check result programmatically
- **Optional extras documentation** - README now documents `pip install figrecipe[seaborn,imaging,all]`

### Changed
- **`save()` API refactored** - Now returns `(image_path, yaml_path, result)` tuple
- **Path extension controls format** - `.png`, `.pdf`, `.svg`, `.jpg` supported
- **Default DPI** - Changed from 100 to 300 for publication quality
- **Development Status** - Updated from Alpha to Beta
- **Validation message** - "Validation: PASSED" → "Reproducible Validation: PASSED"

### Fixed
- **Legend styling in dark mode** - Font size, background color, and text color now applied via rcParams
- **`unload_style()` reset** - Now properly resets matplotlib rcParams to defaults
- **SCITEX preset alias** - Fixed alias direction (FIGRECIPE → SCITEX)
- **FTS typo** - "Statics" → "Statistics"

## [0.3.4] - 2025-12-21

### Added
- **Style presets** - Built-in style presets for easy switching:
  - `SCIENTIFIC` (default): Publication-quality with colorblind-friendly Wong 2011 palette
  - `MINIMAL`: Clean, minimal design with grayscale emphasis
  - `PRESENTATION`: Large fonts and bold lines for slides
- **`ps.list_presets()`** - List all available style presets
- **Custom YAML styles** - Load your own style files: `ps.load_style("/path/to/style.yaml")`
- **Reproducibility validation** - Validate recipe reproduces original figure:
  - `ps.save(fig, path, validate=True)` - Validate on save
  - `ps.validate(path)` - Standalone validation
  - Returns `ValidationResult` with MSE, dimensions, PSNR
- **Layout recording** - `subplots_adjust` parameters now recorded for pixel-perfect reproduction
- **Style recording** - Style parameters recorded and re-applied during reproduction

### Changed
- Renamed brand-specific "SCITEX" references to generic "SCIENTIFIC" preset
- `ps.load_style()` now accepts preset names: `ps.load_style("MINIMAL")`
- Default style is now the SCIENTIFIC preset

### Fixed
- **Pixel-perfect reproduction** - MM-layout and styled figures now reproduce with MSE=0

## [0.3.2] - 2025-12-21

### Added
- **Colorblind-friendly color palette** - Scientific color palette automatically applied via rcParams
  - Blue (#0072B2), Orange (#D55E00), Green (#009E73), Purple (#CC79A7), etc.
  - Access via `style.colors.palette` or auto-cycling in plots
- **Transparent background** - Default light theme now uses transparent background

### Fixed
- **Title overlap in multi-panel figures** - Added proper `subplots_adjust()` based on mm layout parameters
- **n_ticks** - Changed default from 5 to 4 for cleaner tick labels

### Changed
- Style applier now sets matplotlib color cycle from style palette

## [0.3.1] - 2025-12-21

### Fixed
- **Seaborn duplicate recording** - Seaborn calls no longer record underlying matplotlib calls (e.g., `ax.scatter()` from `sns.scatterplot()`)
- **Seaborn sizes parameter** - `sizes=(min, max)` tuples now correctly serialize and deserialize, fixing the legend reproduction issue where all size values were listed instead of grouped ranges

## [0.3.0] - 2025-12-21

### Added
- **MM-based layout system** for publication-quality figures
  - `axes_width_mm`, `axes_height_mm` parameters for precise axes sizing
  - `margin_left_mm`, `margin_right_mm`, `margin_bottom_mm`, `margin_top_mm` for margins
  - `space_w_mm`, `space_h_mm` for spacing between axes in multi-panel figures
- **Style system** inspired by SciTeX
  - `ps.load_style()` to load style configuration from YAML
  - `ps.apply_style()` to apply publication-quality styling to axes
  - `ps.STYLE` proxy for quick access to default style
  - `FIGRECIPE_STYLE.yaml` default configuration with:
    - Font sizes (axis labels, tick labels, title, legend)
    - Line thicknesses in mm
    - Tick parameters in mm
    - Theme support (light/dark mode)
- **Unit conversion utilities**
  - `ps.mm_to_inch()`, `ps.inch_to_mm()`
  - `ps.mm_to_pt()`, `ps.pt_to_mm()`
- Example `06_mm_layout_and_style.py` demonstrating new features

### Changed
- `ps.subplots()` now accepts mm-based layout parameters
- `ps.subplots()` accepts `apply_style_mm=True` for automatic style application
- Version updated to 0.3.0

## [0.2.0] - 2025-12-21

### Added
- CHANGELOG.md for tracking version history
- Version bump for PyPI publication

### Changed
- Version updated to 0.2.0

## [0.1.0] - 2025-12-21

### Added
- Core recording functionality via `ps.subplots()` wrapper
- YAML-based recipe format for figure serialization
- `ps.save()` function to export figures as recipes
- `ps.reproduce()` function to recreate figures from recipes
- `ps.info()` function to inspect recipe metadata
- CSV as default data format for human readability
- NPZ format support for binary data storage
- External data file support for large arrays (>100 elements)
- Custom call IDs for identifying plot elements
- Selective call reproduction via `calls` parameter
- Seaborn integration (`ps.sns.scatterplot()`, `ps.sns.lineplot()`, etc.)
- DataFrame column serialization for seaborn plots
- Makefile for common development tasks
- Comprehensive test suite (40 tests)
- Example scripts demonstrating core functionality

### Supported matplotlib methods
- `plot()` - line plots
- `scatter()` - scatter plots
- `bar()`, `barh()` - bar charts
- `fill_between()` - filled areas
- `step()` - step plots
- `errorbar()` - error bar plots
- `hist()` - histograms
- `imshow()` - image display
- `contour()`, `contourf()` - contour plots
- `set_xlabel()`, `set_ylabel()`, `set_title()` - decorations
- `legend()`, `grid()` - additional decorations

### Supported seaborn functions
- `scatterplot()` - scatter plots with hue/size support
- `lineplot()` - line plots with confidence intervals
- Additional functions available but may need further testing

[0.24.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.24.0...v0.24.1
[0.24.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.16.2...v0.17.0
[0.16.2]: https://github.com/ywatanabe1989/figrecipe/compare/v0.16.1...v0.16.2
[0.16.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.7.6...v0.8.0
[0.7.6]: https://github.com/ywatanabe1989/figrecipe/compare/v0.7.5...v0.7.6
[0.6.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.3.4...v0.5.0
[0.3.4]: https://github.com/ywatanabe1989/figrecipe/compare/v0.3.2...v0.3.4
[0.3.2]: https://github.com/ywatanabe1989/figrecipe/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/ywatanabe1989/figrecipe/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ywatanabe1989/figrecipe/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ywatanabe1989/figrecipe/releases/tag/v0.1.0
