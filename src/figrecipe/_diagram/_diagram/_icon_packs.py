"""Registry of versioned local icon packs and their licence metadata."""

import re
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Optional

IconResolver = Callable[[str], str | Path]
_PACKS: dict[str, Path | IconResolver] = {}
_PACK_INFO: dict[str, dict] = {}
_PACK_ID = r"[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9_.-]*"
_REFERENCE = re.compile(rf"({_PACK_ID}):(.*)")
_ASSET_NAME = re.compile(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*")


def register_icon_pack(
    pack: str,
    resolver: str | Path | IconResolver,
    *,
    license: Optional[str] = None,
    attribution: Optional[str] = None,
    url: Optional[str] = None,
) -> None:
    """Register a name@version with an SVG directory or local-file resolver.

    ``license`` (an SPDX id such as ``"CC-BY-4.0"``), ``attribution`` (the
    credit line the licence asks for) and ``url`` are recorded in the recipe
    of every diagram that uses the pack, and returned by
    ``Diagram.icon_credits()`` for captions or acknowledgements.
    """
    if not re.fullmatch(_PACK_ID, pack):
        raise ValueError(f"Invalid icon pack {pack!r}; expected name@version")
    provider = resolver if callable(resolver) else Path(resolver).resolve()
    if pack in _PACKS and _PACKS[pack] != provider:
        raise ValueError(f"Icon pack {pack!r} is already registered")
    _PACKS[pack] = provider
    name, version = pack.split("@", 1)
    info = {"pack": pack, "name": name, "version": version}
    info.update(
        {
            k: v
            for k, v in (
                ("license", license),
                ("attribution", attribution),
                ("url", url),
            )
            if v is not None
        }
    )
    _PACK_INFO[pack] = info


def pack_of(source: str) -> Optional[str]:
    """Return the ``name@version`` of a pack reference, else None."""
    match = _REFERENCE.fullmatch(str(source))
    return match.group(1) if match else None


def icon_assets(icons: Iterable[dict]) -> list[dict]:
    """Per-asset provenance for the pack icons among ``icons`` (IconSpec dicts).

    Each record names the pack, its version, the icon, the SHA-256 of the
    asset file (set when the diagram renders) and the pack's licence and
    attribution, so the credit and the exact file are derivable from the
    recipe alone. Plain file icons are not listed here; the file itself is
    recorded as a Clew input when it is drawn.
    """
    records = []
    for icon in icons:
        pack = pack_of(icon.get("source", ""))
        if pack is None:
            continue
        name, version = pack.split("@", 1)
        info = _PACK_INFO.get(pack, {})
        record = {
            "id": icon.get("id"),
            "pack": pack,
            "name": name,
            "version": version,
            "icon": str(icon["source"]).split(":", 1)[1],
            "sha256": icon.get("sha256"),
        }
        record.update(
            {k: info[k] for k in ("license", "attribution", "url") if k in info}
        )
        if icon.get("local_file"):
            record["file"] = icon["local_file"]  # in-project copy (bundle-able)
        source = _icon_source(pack, record["icon"])
        if source:
            record["source"] = source  # per-icon credit from icon_mapping.csv
        records.append(record)
    return records


def find_icon_assets(obj) -> list[dict]:
    """Collect every ``icon_assets`` record nested anywhere in a recipe."""
    found: list[dict] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "icon_assets" and isinstance(value, list):
                found.extend(v for v in value if isinstance(v, dict))
            else:
                found.extend(find_icon_assets(value))
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            found.extend(find_icon_assets(value))
    return found


def credits_text(records: Iterable[dict]) -> str:
    """One caption sentence per pack used, from its attribution (deduplicated)."""
    lines = []
    for info in records:
        line = info.get("attribution")
        if line is None and info.get("source"):
            line = f"Icons: {info['source']}."
        if line is None:
            line = f"Icons: {info['pack']}"
            if info.get("license"):
                line += f" ({info['license']})"
            line += "."
        lines.append(line)
    return " ".join(dict.fromkeys(lines))


def normalize_icon_name(stem: str) -> str:
    """``"rocket-solid-full (3)"`` -> ``"rocket-solid-full-3"`` (valid icon name)."""
    return re.sub(r"[^a-zA-Z0-9_]+", "-", stem).strip("-")


MAPPING_FILE = "icon_mapping.csv"
_FILE_COLUMNS = ("included_svg", "svg", "file", "path")
_NAME_COLUMNS = ("name", "module", "icon_id")
_SOURCE_COLUMNS = ("included_source", "source", "attribution")


def _first(row: dict, columns) -> str:
    return next((row[c].strip() for c in columns if (row.get(c) or "").strip()), "")


def _pack_mapping(root: Path) -> list[tuple[str, Path, str]]:
    """Rows of an optional ``icon_mapping.csv``: (alias, svg path, source).

    Recognised columns: the file (``included_svg``/``svg``/``file``/``path``,
    relative to the pack folder), an alias (``name``/``module``/``icon_id``)
    and a per-icon credit (``included_source``/``source``/``attribution``).
    """
    import csv

    mapping = root / MAPPING_FILE
    if not mapping.is_file():
        return []
    rows = []
    with mapping.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            rel = _first(row, _FILE_COLUMNS)
            if not rel:
                continue
            path = (root / rel).resolve()
            if path.is_relative_to(root) and path.is_file():
                alias = normalize_icon_name(_first(row, _NAME_COLUMNS))
                rows.append((alias, path, _first(row, _SOURCE_COLUMNS)))
    return rows


def _pack_index(root: Path) -> dict[str, Path]:
    """Icon name -> SVG path for a directory pack.

    Names are the normalised relative paths (``solid/server``,
    ``icons/clew``), the bare file stem when it is unique (``clew``), and
    the aliases from an ``icon_mapping.csv`` when the folder has one.
    """
    index: dict[str, Path] = {}
    stems: dict[str, list[Path]] = {}
    for svg in sorted(root.rglob("*.svg")):
        rel = svg.relative_to(root).with_suffix("")
        parts = [normalize_icon_name(p) for p in rel.parts]
        index.setdefault("/".join(parts), svg.resolve())
        stems.setdefault(parts[-1], []).append(svg.resolve())
    for stem, paths in stems.items():
        if len(paths) == 1:
            index.setdefault(stem, paths[0])
    for alias, path, _source in _pack_mapping(root):
        if alias:
            index.setdefault(alias, path)
    return index


def _icon_source(pack: str, icon: str) -> str:
    """Per-icon credit from the pack's ``icon_mapping.csv``, else ""."""
    provider = _PACKS.get(pack)
    if provider is None or callable(provider):
        return ""
    path = _pack_index(provider).get(icon)
    return next((src for _a, p, src in _pack_mapping(provider) if p == path), "")


def list_icons(pack: str) -> list[str]:
    """Names usable as ``"<pack>:<name>"`` for a registered directory pack."""
    provider = _PACKS.get(pack)
    if provider is None:
        raise ValueError(f"Icon pack {pack!r} is not registered")
    if callable(provider):
        raise ValueError(
            f"Icon pack {pack!r} uses a resolver; its names cannot be listed"
        )
    return sorted(_pack_index(provider))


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
        if not asset.is_file():
            # Downloaded files are often named "rocket-solid-full (3).svg";
            # they are addressed by their normalised name "rocket-solid-full-3".
            asset = _pack_index(provider).get(name, asset)
        if not asset.is_relative_to(provider):
            raise ValueError(f"Icon {source!r} resolves outside its pack directory")
    if not asset.is_file():
        raise FileNotFoundError(f"Icon {source!r} did not resolve to a file: {asset}")
    if asset.suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg"}:
        raise ValueError(f"Unsupported icon format for {source!r}: {asset.suffix}")
    return asset
