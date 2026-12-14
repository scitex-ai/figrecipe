#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Record the font a figure REQUESTED, not the one this host resolved.

``ensure_font_family`` appends a CJK-capable face to ``font.family`` and
``font.sans-serif`` so Japanese/Chinese/Korean glyphs never render as tofu.
WHICH face that is depends on the fonts this host can see (IPAexGothic here,
Noto Sans CJK JP there, none on a bare runner). Captured verbatim, that name
made the same figure write a different recipe -- and a different
content-derived id -- on every host.

So the recipe records the request instead. When a font list is the one
figrecipe itself set, it is written with :data:`CJK_FALLBACK` in place of the
resolved face (and with it even when this host has no CJK face, so a host
with one and a host without one write the same bytes). Replay swaps the
token for whatever CJK face the REPLAYING host has, so rendering is
unchanged. A font list the user set is recorded verbatim.

The resolved faces are host state, not figure content: they never go into the
recipe. :func:`font_environment` reports them, and ``save_recipe`` hands that
report to the active scitex-clew session's run metadata (see
``_serializer._clew.record_environment``), where the run's other environment
facts live.
"""

from typing import Any, Dict, List, Optional

#: Stands for "the CJK fallback face of whichever host renders this".
CJK_FALLBACK = "figrecipe:cjk-fallback"

#: The font lists rcParams keys figrecipe manages.
FONT_KEYS = ("font.family", "font.sans-serif")

# key -> (the exact list figrecipe last set, the same list as requested).
_MANAGED: Dict[str, tuple] = {}


def note_managed(key: str, base: List[str], cjk: Optional[str]) -> List[str]:
    """Remember that figrecipe set *key*; return the list to set on rcParams.

    *base* is the requested list without a CJK face; *cjk* the face this host
    resolved (or None). The live list is ``base + [cjk]``; the recorded one is
    ``base + [CJK_FALLBACK]``.
    """
    live = list(base) + ([cjk] if cjk and cjk not in base else [])
    _MANAGED[key] = (list(live), list(base) + [CJK_FALLBACK])
    return live


def requested_fonts(live: Dict[str, Any]) -> Dict[str, List[str]]:
    """The recorded (requested) form of each managed font list still in effect.

    *live* maps rcParams keys to their current values. A key whose live value
    is no longer the one figrecipe set (the user changed it) is left out, so
    the caller records the user's value verbatim.
    """
    out: Dict[str, List[str]] = {}
    for key in FONT_KEYS:
        managed = _MANAGED.get(key)
        if managed is not None and list(live.get(key) or []) == managed[0]:
            out[key] = list(managed[1])
    return out


def resolve_requested(value: Any) -> Any:
    """Replace :data:`CJK_FALLBACK` in a recorded font list with this host's face.

    The token is dropped when this host has no CJK face. Any other value is
    returned unchanged (recipes written before the token existed included).
    """
    if not isinstance(value, list) or CJK_FALLBACK not in value:
        return value
    from ._fonts import cjk_font

    cjk = cjk_font()
    out: List[Any] = []
    for item in value:
        if item == CJK_FALLBACK:
            if cjk and cjk not in out:
                out.append(cjk)
        elif item not in out:
            out.append(item)
    return out


def font_environment() -> Dict[str, Any]:
    """What this host resolved for the requested fonts (environment, not recipe).

    ``cjk_fallback`` is the CJK face standing in for :data:`CJK_FALLBACK`
    (None when the host has none); ``sans_serif`` is the first entry of
    ``font.sans-serif`` the font manager can load exactly -- the face Latin
    text actually renders in.
    """
    import matplotlib as mpl

    from ._fonts import cjk_font, font_is_available

    sans = next(
        (
            name
            for name in mpl.rcParams["font.sans-serif"]
            if name != "sans-serif" and font_is_available(name)
        ),
        None,
    )
    return {"cjk_fallback": cjk_font(), "sans_serif": sans}


__all__ = [
    "CJK_FALLBACK",
    "FONT_KEYS",
    "font_environment",
    "note_managed",
    "requested_fonts",
    "resolve_requested",
]
