"""Font Awesome fetch-and-pin helper, exercised offline with a tiny archive."""

import hashlib
import uuid
import zipfile

import pytest

_SERVER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
    '<path d="M64 32H448V224H64Z M64 288H448V480H64Z"/></svg>'
)


def _release_zip(tmp_path, version):
    """A miniature release archive with the real desktop-zip layout."""
    path = tmp_path / f"fontawesome-free-{version}-desktop.zip"
    top = f"fontawesome-free-{version}-desktop"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(f"{top}/svgs/solid/server.svg", _SERVER)
        zf.writestr(f"{top}/svgs/regular/envelope.svg", _SERVER)
        zf.writestr(f"{top}/LICENSE.txt", "CC BY 4.0")
        zf.writestr(f"{top}/otfs/ignored.otf", "font")
        zf.writestr("../escape.svg", _SERVER)
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def version():
    """A fresh version per test, so each registers its own pack id."""
    return f"9.9.2-{uuid.uuid4().hex[:8]}"


@pytest.fixture
def cached_pack(tmp_path, version):
    """Install a verified archive, then delete it so only the cache remains."""
    from figrecipe.diagram import use_fontawesome

    archive, digest = _release_zip(tmp_path, version)
    cache = tmp_path / "cache"
    use_fontawesome(version, sha256=digest, archive=archive, cache_dir=cache)
    archive.unlink()
    return cache, digest


@pytest.fixture
def fa_diagram(cached_pack, version):
    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon(
        "srv", f"fontawesome@{version}:solid/server", 25, 15, width_mm=10, height_mm=10
    )
    return diagram


def test_unpinned_version_is_refused(tmp_path):
    # Arrange
    from figrecipe.diagram import use_fontawesome

    # Act
    kwargs = {"cache_dir": tmp_path, "download": False}
    # Assert
    with pytest.raises(ValueError, match="not pinned"):
        use_fontawesome("0.0.0-test", **kwargs)


def test_checksum_mismatch_is_refused(tmp_path):
    # Arrange
    from figrecipe.diagram import use_fontawesome

    archive, _ = _release_zip(tmp_path, "9.9.1")
    # Act
    kwargs = {"sha256": "0" * 64, "archive": archive, "cache_dir": tmp_path / "c"}
    # Assert
    with pytest.raises(ValueError, match="checksum mismatch"):
        use_fontawesome("9.9.1", **kwargs)


def test_checksum_mismatch_caches_nothing(tmp_path):
    # Arrange
    from figrecipe.diagram import use_fontawesome

    archive, _ = _release_zip(tmp_path, "9.9.1")
    # Act
    try:
        use_fontawesome(
            "9.9.1", sha256="0" * 64, archive=archive, cache_dir=tmp_path / "c"
        )
    except ValueError:
        pass  # the refusal itself is asserted in test_checksum_mismatch_is_refused
    # Assert
    assert not (tmp_path / "c" / "fontawesome-free-9.9.1").exists()


def test_cached_pack_is_served_offline(cached_pack, version):
    # Arrange
    from figrecipe.diagram import use_fontawesome

    cache, digest = cached_pack
    # Act
    pack = use_fontawesome(version, sha256=digest, download=False, cache_dir=cache)
    # Assert
    assert pack == f"fontawesome@{version}"


def test_only_svgs_are_extracted_from_the_archive(cached_pack, version):
    # Arrange
    cache, _ = cached_pack
    root = cache / f"fontawesome-free-{version}"
    # Act
    svgs = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.svg"))
    # Assert
    assert svgs == ["regular/envelope.svg", "solid/server.svg"]


def test_archive_members_cannot_escape_the_cache(cached_pack, tmp_path):
    # Arrange
    cache, _ = cached_pack
    # Act
    escaped = list(tmp_path.glob("**/escape.svg"))
    # Assert
    assert escaped == []


def test_font_awesome_icon_is_vector_in_pdf(fa_diagram, tmp_path):
    # Arrange
    target = tmp_path / "fa.pdf"
    # Act
    out = fa_diagram.save(target, save_debug=False)
    # Assert
    assert b"/Subtype /Image" not in out.read_bytes()


def test_font_awesome_credit_names_release_and_licence(fa_diagram, version):
    # Arrange
    expected = f"Font Awesome Free {version} by Fonticons, Inc."
    # Act
    credits = fa_diagram.icon_credits()
    # Assert
    assert expected in credits and "CC BY 4.0" in credits


def test_font_awesome_licence_is_recorded_in_the_recipe(fa_diagram, version):
    # Arrange
    fa_diagram.render()
    # Act
    (record,) = fa_diagram.to_dict()["icon_assets"]
    # Assert
    assert (record["license"], record["version"]) == ("CC-BY-4.0", version)


def test_not_cached_and_download_disabled_raises(tmp_path):
    # Arrange
    from figrecipe.diagram import use_fontawesome

    # Act
    kwargs = {"download": False, "cache_dir": tmp_path}
    # Assert
    with pytest.raises(FileNotFoundError, match="not cached"):
        use_fontawesome(**kwargs)


def test_default_version_is_pinned_to_an_https_url_and_sha256():
    # Arrange
    from figrecipe._diagram._diagram._fontawesome import (
        DEFAULT_FONTAWESOME_VERSION,
        FONTAWESOME_PINS,
    )

    # Act
    url, digest = FONTAWESOME_PINS[DEFAULT_FONTAWESOME_VERSION]
    # Assert
    assert url.startswith("https://") and len(digest) == 64


def test_icon_asset_records_name_and_svg_sha256(fa_diagram, cached_pack, version):
    # Arrange
    cache, _ = cached_pack
    svg = cache / f"fontawesome-free-{version}" / "solid" / "server.svg"
    fa_diagram.render()
    # Act
    (record,) = fa_diagram.to_dict()["icon_assets"]
    # Assert
    assert (record["icon"], record["sha256"]) == (
        "solid/server",
        hashlib.sha256(svg.read_bytes()).hexdigest(),
    )


def test_caption_credit_is_derived_from_the_saved_recipe(fa_diagram, tmp_path, version):
    # Arrange
    from figrecipe.diagram import icon_credits

    out = fa_diagram.save(tmp_path / "cap" / "fa.png", save_debug=False)
    # Act
    credit = icon_credits(out.with_suffix(".yaml"))
    # Assert
    assert credit.startswith(f"Icons: Font Awesome Free {version} by Fonticons, Inc.")
