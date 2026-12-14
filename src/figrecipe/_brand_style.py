#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Brand-triggered global style application.

When a parent package sets ``FIGRECIPE_BRAND`` to a known brand (currently
only ``"scitex.plt"``), importing figrecipe auto-applies that brand's house
plotting style globally — registering fonts, pushing rcParams, and setting
the colour cycle — so that even plain ``plt.subplots()`` / ``plt.plot()``
calls follow the preset, without the parent needing its own auto-config.

This makes ``scitex.plt`` a pure zero-code alias to figrecipe: the parent only
sets ``os.environ["FIGRECIPE_BRAND"] = "scitex.plt"`` before importing.

Plain ``import figrecipe`` (default brand ``"figrecipe"``) is unaffected: this
module is a no-op unless a recognised brand is set. Application is idempotent
and best-effort — any failure is swallowed so it can never break import.
"""

from __future__ import annotations

from ._utils._optional import missing_extra

try:
    import scitex_logging as slogging
except ImportError as exc:  # pragma: no cover - supplied by a figrecipe extra
    raise missing_extra(exc) from exc

# Brands that should auto-apply the SCITEX house style on import.
_SCITEX_BRANDS = frozenset({"scitex.plt"})

# Guard so repeated imports / reloads don't re-run the side effects.
_APPLIED = False


def apply_brand_style(brand: str) -> bool:
    """Apply the global house style for *brand*, once.

    Parameters
    ----------
    brand : str
        Value of ``FIGRECIPE_BRAND``.

    Returns
    -------
    bool
        True if a brand style was applied, False if *brand* is unrecognised
        or the style was already applied.
    """
    global _APPLIED

    if _APPLIED:
        return False
    if brand not in _SCITEX_BRANDS:
        return False

    try:
        import matplotlib as mpl
        import matplotlib.pyplot as plt

        from ._configure_mpl import configure_mpl
        from .styles import load_style
        from .styles._fonts import cjk_font, register_arial_fonts

        # 1. Load the SCITEX preset into the global style cache so that
        #    figrecipe.subplots() and configure_mpl() resolve its values.
        try:
            load_style("SCITEX")
        except Exception:
            pass

        # 2. Register Arial (publication default) and pin the font family.
        #
        #    font.family is set as a LIST, never a bare string. matplotlib falls
        #    back per GLYPH along that chain, so Latin text still renders in
        #    Arial while a CJK glyph finds a font that actually has it. Pinning
        #    the bare string "Arial" silently discards the CJK entry that
        #    ensure_font_family() put there, and there is no error -- the glyph
        #    just renders as an empty box.
        #
        #    Measured 2026-09-02 on a real document (SOHO 入居申請の根拠資料):
        #    1140 "missing from font(s) Arial" warnings, every Japanese label a
        #    tofu box, while the ASCII percentages beside them were correct.
        #    The CJK font was installed and found the whole time; this line
        #    threw it away.
        arial_ok = register_arial_fonts()
        if arial_ok:
            family = ["Arial"]
            sans = ["Arial", "Helvetica", "DejaVu Sans", "Liberation Sans"]
        else:
            family = ["sans-serif"]
            sans = ["Helvetica", "DejaVu Sans", "Liberation Sans", "sans-serif"]
            import logging

            slogging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

        # Recipes record the CJK request as a token, not this host's face.
        from .styles._font_request import note_managed

        cjk = cjk_font()
        mpl.rcParams["font.family"] = note_managed("font.family", family, cjk)
        mpl.rcParams["font.sans-serif"] = note_managed("font.sans-serif", sans, cjk)

        # 3. Push the bulk of the rcParams + colour cycle via figrecipe's own
        #    global configurer (autolayout=True matches the scitex original).
        configure_mpl(plt, autolayout=True)

        # 4. Mathtext defaults (not covered by configure_mpl).
        mpl.rcParams["mathtext.fontset"] = "dejavusans"
        mpl.rcParams["mathtext.default"] = "regular"

        _APPLIED = True
        return True
    except Exception:
        # Never let styling break `import figrecipe`.
        return False


# EOF
