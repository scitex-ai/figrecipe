"""Smoke import mirror for figrecipe._bundle._paths.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

from zipfile import ZipFile

import pytest


def test_import__bundle__paths_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._bundle._paths"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(
    ("member", "expected"),
    [("notes/draft-spec.json", False), ("figure/spec.json", True)],
)
def test_bundle_predicates_require_the_exact_manifest_name(tmp_path, member, expected):
    # Arrange
    from figrecipe.io import bundle_exists, is_bundle_path

    path = tmp_path / "received.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(member, "{}")

    # Act
    result = (is_bundle_path(path), bundle_exists(path))

    # Assert
    assert result == (expected, expected)
