---
description: |
  [TOPIC] Env Vars
  [DETAILS] see general/10_arch-environment-variables.md.
tags: [figrecipe-env-vars, figrecipe]
---


# figrecipe — Environment Variables

| Variable | Purpose | Default | Type |
|---|---|---|---|
| `FIGRECIPE_CJK_FONT` | Installed font for Japanese and other CJK text ([05_styles.md](05_styles.md)). | built-in list | font name |
| `FIGRECIPE_MANUSCRIPT_MODE` | Leave captions out of the image; the recipe keeps them. | off | `1` |
| `FIGRECIPE_BRAND`, `FIGRECIPE_ALIAS` | Name under which another package offers figrecipe. | `figrecipe`, `fr` | str |
| `SOURCE_DATE_EPOCH` | Reproducible recipes: fixed `created`/`timestamp` stamps and a content-derived figure `id`. | unset | int (seconds since 1970-01-01 UTC) |

## Reproducible recipes (`SOURCE_DATE_EPOCH`)

By default a saved recipe records the wall-clock time (`created`, each
call's `timestamp`) and a random figure `id`, so redrawing an unchanged
figure rewrites its recipe. Set the standard reproducible-builds variable
([spec](https://reproducible-builds.org/specs/source-date-epoch/)) to make
the same script write a byte-identical recipe on every run:

```bash
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) python plot.py
```

- `created` and every call `timestamp` become that time in UTC
  (`2023-11-14T22:13:20+00:00`).
- An auto-generated `id` becomes `fig_<8 hex>` of the SHA-256 of the
  recipe (id blanked), its file name and the data files it references:
  the same figure always gets the same id, different figures get different
  ids. An id you set yourself, or one loaded from a recipe, is kept.
- Unset or empty: behaviour unchanged. A malformed value (not a
  non-negative integer) raises `ValueError`.
- Fonts are recorded as requested, so the recipe is also the same on hosts
  with different installed fonts. The CJK fallback that figrecipe appends to
  the font chain is written as `figrecipe:cjk-fallback`, and each replay
  resolves it to the CJK face installed there (`FIGRECIPE_CJK_FONT`, then
  the built-in candidate list). The face this host resolved is host state,
  so it never goes into the recipe. Inside a scitex-clew session it is
  stored in the run's metadata under `figrecipe_fonts`
  (`{recipe, cjk_fallback, sans_serif}`).

## Not environment variables

- Dark figures: `fr.load_style("SCITEX_DARK")`.
- Whether scitex-stats is installed: `figrecipe.utils.SCITEX_STATS_AVAILABLE`.
- `FIGRECIPE_CONFIG` is ignored, with a warning.
