---
description: |
  [TOPIC] Styles
  [DETAILS] loading, applying, and customizing SCITEX/MATPLOTLIB styles and dark themes.
tags: [figrecipe-styles, figrecipe]
---

# Styles

## What the SCITEX style is

`SCITEX` is figrecipe's default **publication-quality** style — a Nature/journal-
oriented look defined in millimetres (so figures are print-exact regardless of
DPI) rather than inches/points. It is the house style of the SciTeX ecosystem;
`scitex.plt` activates it automatically (via `FIGRECIPE_BRAND="scitex.plt"`, which
triggers `figrecipe._brand_style`).

Source of truth: `figrecipe/styles/presets/SCITEX.yaml` (the `load_style("SCITEX")`
preset). Change single values with a dict, `fr.subplots(style={"title_font_size_pt":
9})`; the names are the keys of `fr.SCITEX_STYLE`. Sizes of the axes go in as arguments
(`axes_width_mm=`): in this dict they are ignored.

What it sets (from `SCITEX.yaml`):

```yaml
axes:
  width_mm: 40        # ~1 : 0.7 aspect
  height_mm: 28
  thickness_mm: 0.2   # spines; top/right hidden
margins:              # final output margin after auto-crop
  left_mm: 1
  right_mm: 1
  bottom_mm: 1
  top_mm: 1
spacing:
  horizontal_mm: 10   # between columns
  vertical_mm: 15     # between rows (title + xlabel space)
fonts:
  family: "Arial"     # install it: without it one figure mixes other fonts
  axis_label_pt: 7
  tick_label_pt: 7
  title_pt: 8
  suptitle_pt: 7
  legend_pt: 6
ticks:
  length_mm: 0.8
  thickness_mm: 0.2
  direction: "out"
  n_ticks_min: 3      # 3–4 per axis
  n_ticks_max: 4
lines:
  linewidth_mm: 0.32         # general default (ax.plot, KDE, single lines)
  signal_linewidth_mm: 0.12  # dense signal traces: opt in with lw="signal"
  trace_mm: 0.12             # back-compat alias of signal_linewidth_mm
markers:
  scatter_mm: 0.8
legend:
  frameon: false      # frameless; pass ax.legend(frameon=True) for a box
diagram:              # add_box(icon=...) slot; outlines = ticks/axes 0.2 mm, arrows = lines 0.32 mm
  icon_size_mm: 8.0   # >= text block of a 7 pt box; gap icon_gap_mm 2.0, colour icon_color #333333
# + mathtext upright, 300 DPI save, SCITEX colour palette ("blue" → SciTeX blue).
```

Legend handles use the line width of the artist they stand for (an `ax.plot`
entry at 0.32 mm, a `lw="signal"` entry at 0.12 mm). Explicit mm geometry
overrides the style's `constrained_layout`: see `26_tight-layout-and-page-filling.md`.

Variants: `SCITEX_DARK` (dark background), `MATPLOTLIB` (vanilla defaults).

## fr.load_style()

```python
def load_style(
    style="SCITEX",      # preset name or path to YAML; None/False = unload_style()
    dark=False,          # apply dark theme transformation
    background=None,     # override background: "white", "transparent", etc.
) -> DotDict | None
```

After calling `load_style()`, subsequent `fr.subplots()` calls automatically use the loaded style.

## Japanese and other CJK labels

Install a font with the glyphs you need in the environment that creates and
reproduces the figure. Figrecipe does not install or embed font files. The
configured Latin face (Arial in SCITEX) alone does not cover Japanese.

List the actual installed family names, then check the exact family you intend
to use. A fallback face is not evidence that the requested family is installed:

```bash
figrecipe list-fonts --search "Noto" --json
figrecipe list-fonts --check "Noto Sans JP" --json
```

A missing family produces `"available": false` and exit status 1. Install it
before continuing. Use your installed family's exact name; `Noto Sans JP` is
an example, and `IPAexGothic` is another possible choice when installed.

For recorded plots, `FIGRECIPE_CJK_FONT` selects an installed fallback before
the built-in candidate list. Set it before the first font lookup in a fresh
Python process, for example when running the following script:

```bash
FIGRECIPE_CJK_FONT="Noto Sans JP" python my_figure.py
```

```python
import figrecipe as fr

fr.load_style("SCITEX")
fig, ax = fr.subplots()
ax.plot([0, 1, 2], [1, 3, 2])
ax.set_title("日本語")
ax.set_xlabel("月")
fr.save(fig, "japanese.png", validate=True)
```

Use the same font environment when reproducing the recipe. Restart Python after
installing a font or changing the override, because fallback resolution is
cached. An unavailable override warns and tries the built-in candidates; it
does not install the missing font. Avoid changing native Matplotlib `Text`
objects after plotting: those mutations are not recorded and can make recipe
validation fail. This workflow does not establish standalone Diagram box/arrow
font support or preserve manual `rcParams` font preference order.

## Built-in presets

| Preset | Description |
|--------|-------------|
| `"SCITEX"` / `"FIGRECIPE"` | Scientific publication style (default) |
| `"SCITEX_DARK"` / `"FIGRECIPE_DARK"` | Dark variant |
| `"MATPLOTLIB"` | Vanilla matplotlib defaults |

```python
import figrecipe as fr

# Scientific publication style (default)
fr.load_style()
fr.load_style("SCITEX")  # explicit

# Dark theme
fr.load_style("SCITEX_DARK")
fr.load_style("SCITEX", dark=True)  # equivalent

# Transparent background (default is opaque white)
fr.load_style("SCITEX", background="transparent")

# Vanilla matplotlib; sizes in mm are ignored, with a warning
fr.load_style("MATPLOTLIB")
```

## fr.unload_style() / fr.list_presets()

```python
fr.unload_style()            # resets rcParams, but the next subplots() loads SCITEX again
presets = fr.list_presets()  # ["MATPLOTLIB", "SCITEX"]; the dark variants are not listed
```

## CLI: figrecipe style

```bash
figrecipe style list              # list all presets
figrecipe style show SCITEX       # show SCITEX style details
figrecipe plot spec.yaml --style SCITEX   # use one
# `style apply` and `style reset` act on their own process only: no lasting effect
```

## MCP: plt_list_styles

```python
result = plt_list_styles()
# result: {"presets": ["MATPLOTLIB", "SCITEX"], "count": 2}
```

## Custom style from YAML

```python
fr.load_style("/path/to/my_style.yaml")   # a full copy of SCITEX.yaml, edited
```

## Accessing style values

```python
style = fr.load_style("SCITEX")
style.axes.width_mm   # 40 (default axes width)
style.axes.height_mm
style.fonts.title_pt   # 8 in SCITEX
```

## Style in declarative spec

```yaml
figure:
  width_mm: 80           # the axes, not the page
  height_mm: 60
  style: SCITEX          # applied before plotting
  facecolor: white       # optional opaque background
```
