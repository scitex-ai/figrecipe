---
description: |
  [TOPIC] Env Vars
  [DETAILS] see general/10_arch-environment-variables.md.
tags: [figrecipe-env-vars, figrecipe]
---


# figrecipe — Environment Variables

| Variable | Purpose | Default | Type |
|---|---|---|---|
| `SCITEX_DARK` | Enable dark-mode palette for figures. | `false` | bool |
| `SCITEX_RGB` | Force RGB (vs RGBA) output channel count. | `false` | bool |
| `SCITEX_STATS_AVAILABLE` | Presence flag: set when `scitex_stats` importable; gates stats overlays. | unset | bool (presence) |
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

## Feature flags

- **opt-in:** `SCITEX_DARK=true` switches the palette to dark mode (off by
  default to match publication defaults).
- **opt-in:** `SCITEX_RGB=true` drops the alpha channel (useful for journals
  that reject RGBA).

## Notes

figrecipe is a third-party-compatible package (stands alone from the SciTeX
namespace). The `SCITEX_*` vars above are honored for ecosystem integration
but are not required — figrecipe has matching `FIGRECIPE_*` synonyms for
each, which take precedence when set.

## Audit

```bash
grep -rhoE 'SCITEX_[A-Z0-9_]+' $HOME/proj/figrecipe/src/ | sort -u
```
