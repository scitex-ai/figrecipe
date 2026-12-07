"""Icon pack registry: references, licence metadata and credits."""

from pathlib import Path

import pytest

# Fixed directory: re-registering a pack id with the SAME location is allowed.
_HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize(
    "source, expected",
    [
        ("fontawesome@6.7.2:solid/server", "fontawesome@6.7.2"),
        ("warning", None),
        ("/tmp/a.svg", None),
    ],
)
def test_pack_of_extracts_name_and_version(source, expected):
    # Arrange
    from figrecipe._diagram._diagram._icon_packs import pack_of

    # Act
    result = pack_of(source)
    # Assert
    assert result == expected


@pytest.fixture
def two_packs():
    from figrecipe._diagram._diagram._icon_packs import (
        icon_assets,
        register_icon_pack,
    )

    register_icon_pack(
        "credited@2",
        _HERE,
        license="CC-BY-4.0",
        attribution="Icons by X (CC BY 4.0).",
    )
    register_icon_pack("plain@1", _HERE)
    sources = ["credited@2:a", "plain@1:b", "credited@2:solid/c", "check"]
    return icon_assets(
        [
            {"id": str(i), "source": s, "sha256": "ab" * 32}
            for i, s in enumerate(sources)
        ]
    )


def test_assets_list_every_pack_icon_with_version_name_and_hash(two_packs):
    # Arrange
    records = two_packs
    # Act
    rows = [(r["pack"], r["version"], r["icon"], r["sha256"][:4]) for r in records]
    # Assert
    assert rows == [
        ("credited@2", "2", "a", "abab"),
        ("plain@1", "1", "b", "abab"),
        ("credited@2", "2", "solid/c", "abab"),
    ]


def test_provenance_carries_the_registered_licence(two_packs):
    # Arrange
    records = two_packs
    # Act
    licence = records[0]["license"]
    # Assert
    assert licence == "CC-BY-4.0"


def test_credits_use_attribution_or_a_generic_line(two_packs):
    # Arrange
    from figrecipe._diagram._diagram._icon_packs import credits_text

    # Act
    text = credits_text(two_packs)
    # Assert
    assert text == "Icons by X (CC BY 4.0). Icons: plain@1."


def test_name_escaping_the_pack_directory_is_rejected():
    # Arrange
    from figrecipe._diagram._diagram._icon_packs import (
        register_icon_pack,
        resolve_named_icon,
    )

    register_icon_pack("safe@1", _HERE)
    # Act
    source = "safe@1:../x"
    # Assert
    with pytest.raises(ValueError, match="Invalid icon name"):
        resolve_named_icon(source)


def test_diagram_without_pack_icons_has_no_credits():
    # Arrange
    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=40, height_mm=20)
    diagram.add_icon("w", "warning", 20, 10)
    # Act
    credits = diagram.icon_credits()
    # Assert
    assert credits == ""
