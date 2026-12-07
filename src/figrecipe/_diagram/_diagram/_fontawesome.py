#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch, verify, cache and register Font Awesome Free as an icon pack.

The release archive is pinned by version AND SHA-256; an unpinned version or
an archive whose checksum differs is refused before anything is cached. Once
cached under the user's figrecipe runtime directory, figure builds need no
network. Font Awesome Free icons are licensed CC BY 4.0, so the registered
pack carries the attribution that ``Diagram.icon_credits()`` returns.
"""

import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import Optional, Union

from ._icon_packs import register_icon_pack

#: Pinned releases: version -> (archive URL, SHA-256 of the archive).
#: Checksums were taken from two independent downloads (GitHub release asset
#: and use.fontawesome.com) that matched byte for byte.
FONTAWESOME_PINS = {
    "6.7.2": (
        "https://github.com/FortAwesome/Font-Awesome/releases/download/6.7.2/"
        "fontawesome-free-6.7.2-desktop.zip",
        "22ff7898b429b997a45e1cf89bb869ed3abcc65333d90289181ba5363c8fd19b",
    ),
}
DEFAULT_FONTAWESOME_VERSION = "6.7.2"
_MARKER = "figrecipe-verified.json"


def fontawesome_attribution(version: str = DEFAULT_FONTAWESOME_VERSION) -> str:
    """CC BY 4.0 credit line for Font Awesome Free (caption/acknowledgements)."""
    return (
        f"Icons: Font Awesome Free {version} by Fonticons, Inc. "
        "(https://fontawesome.com), licensed under CC BY 4.0 "
        "(https://creativecommons.org/licenses/by/4.0/)."
    )


def _cache_root(cache_dir: Optional[Union[str, Path]]) -> Path:
    if cache_dir is not None:
        return Path(cache_dir)
    from scitex_config._ecosystem import local_state

    return local_state.user_path("figrecipe", "icon-packs")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, dest: Path) -> None:
    from urllib.request import urlopen

    if not url.startswith("https://"):
        raise ValueError(f"Refusing a non-HTTPS icon pack download: {url}")
    with urlopen(url, timeout=60) as resp, dest.open("wb") as out:  # noqa: S310
        shutil.copyfileobj(resp, out)


def _extract_svgs(archive: Path, target: Path) -> int:
    """Extract only ``*/svgs/<style>/<name>.svg`` and the licence file."""
    count = 0
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            parts = PurePosixPath(info.filename).parts
            if info.is_dir() or ".." in parts or info.filename.startswith("/"):
                continue
            if len(parts) == 4 and parts[1] == "svgs" and parts[3].endswith(".svg"):
                rel = Path(parts[2], parts[3])
            elif len(parts) == 2 and parts[1] == "LICENSE.txt":
                rel = Path("LICENSE.txt")
            else:
                continue
            out = target / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(zf.read(info))
            count += rel.suffix == ".svg"
    return count


def use_fontawesome(
    version: str = DEFAULT_FONTAWESOME_VERSION,
    *,
    sha256: Optional[str] = None,
    archive: Optional[Union[str, Path]] = None,
    download: bool = True,
    cache_dir: Optional[Union[str, Path]] = None,
    previews: bool = True,
) -> str:
    """Make Font Awesome Free available as the ``fontawesome@<version>`` pack.

    Parameters
    ----------
    version : str
        Release version. Must be pinned in ``FONTAWESOME_PINS`` unless an
        explicit ``sha256`` is given.
    sha256 : str, optional
        Expected archive checksum, to pin a release figrecipe does not list.
    archive : path, optional
        A local copy of the release ``.zip`` (air-gapped machines); verified
        against the pinned checksum exactly like a download.
    download : bool
        If False, never touch the network: use the cache or ``archive`` only.
    cache_dir : path, optional
        Cache root; defaults to ``~/.scitex/figrecipe/icon-packs`` (``fontawesome@<version>/``).
        The release is stored unzipped there as ``<style>/<icon>.svg``.
    previews : bool
        Also write ``<style>/<icon>.png`` previews beside the SVGs when the
        pack is installed, for browsing (figures always use the SVG vectors).

    Returns
    -------
    str
        The pack id, e.g. ``"fontawesome@6.7.2"``, for
        ``Diagram.add_icon(..., "fontawesome@6.7.2:solid/server")``.
    """
    pinned = FONTAWESOME_PINS.get(version)
    if sha256 is None:
        if pinned is None:
            raise ValueError(
                f"Font Awesome {version!r} is not pinned in figrecipe "
                f"(pinned: {sorted(FONTAWESOME_PINS)}); pass sha256= to pin it"
            )
        sha256 = pinned[1]
    url = (
        pinned[0]
        if pinned
        else (
            f"https://github.com/FortAwesome/Font-Awesome/releases/download/{version}/"
            f"fontawesome-free-{version}-desktop.zip"
        )
    )
    sha256 = sha256.lower()
    target = _cache_root(cache_dir) / f"fontawesome@{version}"
    marker = target / _MARKER
    cached = False
    if marker.is_file():
        try:
            cached = json.loads(marker.read_text()).get("archive_sha256") == sha256
        except ValueError:
            cached = False
    if not cached:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "fontawesome.zip"
            if archive is not None:
                shutil.copyfile(archive, zip_path)
            elif download:
                _download(url, zip_path)
            else:
                raise FileNotFoundError(
                    f"Font Awesome {version} is not cached at {target} and "
                    "download=False; call use_fontawesome() once with network "
                    "or pass archive=<release zip>"
                )
            actual = _sha256(zip_path)
            if actual != sha256:
                raise ValueError(
                    f"Font Awesome {version} archive checksum mismatch: "
                    f"expected {sha256}, got {actual}; nothing was cached"
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            staging = Path(tempfile.mkdtemp(dir=target.parent))
            try:
                if _extract_svgs(zip_path, staging) == 0:
                    raise ValueError(
                        f"No svgs/ icons found in the Font Awesome {version} archive"
                    )
                if previews:
                    from ._icon_previews import render_icon_previews

                    render_icon_previews(staging)
                (staging / _MARKER).write_text(
                    json.dumps(
                        {"version": version, "archive_sha256": sha256, "url": url}
                    )
                )
                if target.exists():
                    shutil.rmtree(target)
                staging.rename(target)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
    pack = f"fontawesome@{version}"
    register_icon_pack(
        pack,
        target,
        license="CC-BY-4.0",
        attribution=fontawesome_attribution(version),
        url="https://fontawesome.com",
    )
    return pack


__all__ = [
    "DEFAULT_FONTAWESOME_VERSION",
    "FONTAWESOME_PINS",
    "fontawesome_attribution",
    "use_fontawesome",
]

# EOF
