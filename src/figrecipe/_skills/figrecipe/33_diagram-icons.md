---
description: |
  [TOPIC] Vector icons in diagrams (Font Awesome Free, icon packs, plain SVG)
  [DETAILS] Pinned + checksum-verified Font Awesome download cached once, then offline; icons drawn as vector paths in PDF/SVG; CC BY 4.0 credit recorded and returned for captions.
tags: [figrecipe-diagram-icons, figrecipe-diagram]
---

# Diagram icons

Icons in a `Diagram` are drawn as Matplotlib vector paths, so PDF and SVG
exports contain no embedded raster for them.

## Font Awesome Free (recommended)

```python
import figrecipe as fr
from figrecipe.diagram import Diagram, icon_credits, use_fontawesome

fr.load_style("SCITEX")
fa = use_fontawesome()            # "fontawesome@6.7.2"; downloads once, verified
d = Diagram(width_mm=60, height_mm=30)
d.add_icon("srv", f"{fa}:solid/server", 30, 15, width_mm=10, height_mm=10,
           color="#1f4e79")
d.save("figures/server.pdf", save_debug=False)
caption_credit = icon_credits("figures/server.yaml")  # for the caption
```

- **Pinned and verified.** `use_fontawesome()` accepts only versions pinned in
  figrecipe (`FONTAWESOME_PINS`, version + SHA-256) or a version you pin
  yourself with `sha256=`. A download whose checksum differs is refused and
  nothing is cached. Only HTTPS downloads are attempted.
- **Offline after the first call.** The `svgs/` tree is cached under
  `~/.scitex/figrecipe/icon-packs/fontawesome@<version>/`, unzipped, with a
  PNG preview beside every SVG for browsing (`previews=False` to skip;
  `cache_dir=` to override).
  Later calls do not touch the network. Pass `download=False` in build
  scripts to fail loudly instead of downloading.
- **Air-gapped machines:** `use_fontawesome(archive="fontawesome-free-6.7.2-desktop.zip")`
  verifies a local copy of the release zip against the same checksum.
- Names are `<style>/<icon>` as in the release: `solid/…`, `regular/…`,
  `brands/…`.

### Licence: CC BY 4.0 credit is required

Font Awesome Free icons are CC BY 4.0. The credit goes in the caption or
acknowledgements, not inside the figure. Each diagram records what it used:

- The saved `.yaml` recipe (and `d.to_dict()["icon_assets"]`) has one entry
  per pack icon: `pack`, `version`, `icon` (e.g. `solid/server`), `sha256` of
  the SVG, `license: CC-BY-4.0`, `attribution`, `url`. A figure recipe that
  embeds the diagram (`ax.diagram(d)`) carries the same entries.
- Inside a `@stx.session`, the icon's SVG file is recorded as a Clew input of
  the session, so it appears in the figure's provenance graph and is hashed
  like any other source.
- `icon_credits(recipe_yaml_or_diagram)` returns the caption sentence from
  those records, e.g.
  `fr.compose(..., caption=f"System overview. {icon_credits('fig.yaml')}")`.
  `d.icon_credits()` is the same for an in-memory diagram, and
  `fontawesome_attribution("6.7.2")` returns it without a diagram:
  `Icons: Font Awesome Free 6.7.2 by Fonticons, Inc. (https://fontawesome.com), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).`

## Icons inside boxes

Give a box an icon slot instead of placing a free icon on top of it:

```python
d.add_box("hpc", "HPC cluster", icon=f"{fa}:solid/server",
          icon_position="left")   # or "top"; size/gap/colour from the style
```

The size, gap and default colour come from the style's `diagram:` section
(SCITEX: 8 mm, 2 mm, #333333; pass `icon_size_mm=` for one box). Layout grows
auto-sized boxes by the icon plus the gap, places the icon
inside the padding, and lays the text out in the rest. Validation knows about
icons: R11 rejects a slot that does not fit its box, a free icon straddling a
box/container outline and an icon off the canvas; R10 rejects text that
overlaps any icon or overflows its own box's text area. `add_icon` (free
placement) still works.

## The icon file travels with the figure

`Diagram.save("figures/fig.pdf")` copies each pack icon it uses into
`figures/fig_icons/<pack>/<style>/<icon>.svg` (once; later saves reuse the
copy and never touch the user cache) and draws it from there. That copy is
the Clew input of the figure and is listed in the recipe as
`icon_assets[].file`, so a provenance bundle carries it. Pass
`copy_icons=False` to draw from the cache instead. For a diagram embedded in
a figure with `ax.diagram(d)`, call `d.localize_icons("figures/fig_icons")`
first. Saving never reads its own output back, so a re-saved diagram is
never recorded as an input of the run that wrote it.

The helpers are also top-level: `fr.use_fontawesome`, `fr.register_icon_pack`,
`fr.list_icons`, `fr.icon_credits`, `fr.render_icon_previews`,
`fr.fontawesome_attribution`.

## Other packs and your own icons

```python
from figrecipe.diagram import register_icon_pack

register_icon_pack("lab-icons@2.1", "/data/lab-icons/svgs",
                   license="CC-BY-4.0", attribution="Icons: Lab Icons 2.1 (CC BY 4.0).")
d.add_icon("probe", "lab-icons@2.1:probe", 20, 10)
```

A local folder (e.g. your organisation's unzipped icon set) is a pack as is;
keep it outside the repository and register it by path:

```python
from figrecipe.diagram import list_icons, register_icon_pack, render_icon_previews

register_icon_pack("lab-brand@2026.12", "/path/to/unzipped/icon-set")
list_icons("lab-brand@2026.12")   # ['clew', 'icons/clew', 'rocket-solid-full-3', ...]
render_icon_previews("/path/to/unzipped/icon-set", "/tmp/previews")  # PNGs to browse
```

- Names: the relative path without `.svg` (`icons/clew`), the bare stem when
  unique (`clew`); file names are normalised (`rocket (3).svg` → `rocket-3`).
- An `icon_mapping.csv` in the folder adds aliases (`name`/`module`/`icon_id`
  column → file in `included_svg`/`svg`/`file`/`path`) and a per-icon credit
  (`included_source`/`source`/`attribution`), recorded as `source` in
  `icon_assets` and used by `icon_credits()` when the pack has no
  `attribution=`.

A callable can replace the directory: it receives the name and returns a local
SVG/PNG/JPEG path. Recipes store the reference and the asset SHA-256; replay
rejects a changed asset, so register the same pack version before replaying.

A plain file path also works: `d.add_icon("x", "icons/x.svg", ...)`.

## What is drawn as vectors

Supported SVG subset: `path`, `rect`, `circle`, `ellipse`, `line`,
`polyline`, `polygon` inside `g`, transforms, solid fill/stroke colours
(stroke width, caps, joins), one level of `clip-path` to a shape-only
`<clipPath>`,
opacity, `currentColor` and inline `style`.

- Pack icons without an explicit fill use the icon `color`
  (default `#333333`). Plain SVG files keep their own colours; unspecified
  fills are black, or `color` if you pass one.
- Gradients, `<use>`, nested clipping, masks, filters, CSS `<style>`, `<text>`,
  embedded images, dashed strokes and even-odd fills cannot be reproduced.
  Such an icon is rasterised at 300 dpi (needs `svglib` + `reportlab`) with a
  `UserWarning` naming the feature. It is never silently replaced.
- A missing or unreadable icon file raises a `UserWarning` and draws nothing.

## Check that an icon stayed vector

```python
assert b"/Subtype /Image" not in open("figures/server.pdf", "rb").read()
```

See also: [07_diagram](07_diagram.md), [32_clew-provenance](32_clew-provenance.md)
(the resolved icon file is recorded as a Clew input during a session).
