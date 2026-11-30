"""Registry of versioned local icon packs."""

import re
from collections.abc import Callable
from pathlib import Path

IconResolver = Callable[[str], str | Path]
_PACKS: dict[str, Path | IconResolver] = {}
_PACK_ID = r"[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9_.-]*"
_REFERENCE = re.compile(rf"({_PACK_ID}):(.*)")
_ASSET_NAME = re.compile(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*")


def register_icon_pack(pack: str, resolver: str | Path | IconResolver) -> None:
    """Register a name@version with an SVG directory or local-file resolver."""
    if not re.fullmatch(_PACK_ID, pack):
        raise ValueError(f"Invalid icon pack {pack!r}; expected name@version")
    provider = resolver if callable(resolver) else Path(resolver).resolve()
    if pack in _PACKS and _PACKS[pack] != provider:
        raise ValueError(f"Icon pack {pack!r} is already registered")
    _PACKS[pack] = provider


def resolve_named_icon(source: str) -> Path | None:
    """Resolve a registered icon or return None for legacy source forms."""
    match = _REFERENCE.fullmatch(source)
    if match is None:
        return None
    pack, name = match.groups()
    if not _ASSET_NAME.fullmatch(name):
        raise ValueError(f"Invalid icon name {name!r} in {source!r}")
    provider = _PACKS.get(pack)
    if provider is None:
        raise ValueError(f"Icon pack {pack!r} is not registered")
    if callable(provider):
        asset = Path(provider(name)).resolve()
    else:
        asset = (provider / f"{name}.svg").resolve()
        if not asset.is_relative_to(provider):
            raise ValueError(f"Icon {source!r} resolves outside its pack directory")
    if not asset.is_file():
        raise FileNotFoundError(f"Icon {source!r} did not resolve to a file: {asset}")
    if asset.suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg"}:
        raise ValueError(f"Unsupported icon format for {source!r}: {asset.suffix}")
    return asset
