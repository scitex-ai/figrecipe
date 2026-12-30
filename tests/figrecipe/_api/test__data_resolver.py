"""Smoke import mirror for figrecipe._api._data_resolver.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__api__data_resolver_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._api._data_resolver"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_resolve_data_reads_the_current_csv_contents(tmp_path):
    # Arrange
    import os

    from figrecipe._api._data_resolver import resolve_data

    csv = tmp_path / "recorded.csv"
    csv.write_text("time,value\n1,4\n2,9\n", encoding="utf-8")
    initial = list(resolve_data("value", data_file=str(csv)))
    original_stat = csv.stat()

    # Act
    csv.write_text("time,value\n1,7\n2,8\n", encoding="utf-8")
    os.utime(
        csv, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns + 1_000_000_000)
    )
    current = list(resolve_data("value", data_file=str(csv)))

    # Assert
    assert (initial, current) == ([4, 9], [7, 8])


@pytest.mark.parametrize(
    ("contents", "header", "rows"),
    [
        ("value\n3\n7\n", ["value"], [[3], [7]]),
        ("time,value\n1,3\n", ["time", "value"], [[1, 3]]),
        ("value\n3\n", ["value"], [[3]]),
        ("time,value\n\n# Samples\n1,3\n2,7\n", ["time", "value"], [[1, 3], [2, 7]]),
    ],
)
def test_numpy_csv_reader_preserves_rows_and_columns(tmp_path, contents, header, rows):
    # Arrange
    from figrecipe._api._data_resolver import _read_csv_with_numpy

    csv = tmp_path / "measurements.csv"
    csv.write_text(contents, encoding="utf-8")

    # Act
    table = _read_csv_with_numpy(str(csv))

    # Assert
    assert (table["header"], table["data"].tolist()) == (header, rows)


@pytest.mark.filterwarnings("error:genfromtxt:UserWarning")
@pytest.mark.parametrize("body", ["", "\n  \n# No samples\n"])
def test_numpy_csv_header_only_keeps_all_named_columns(tmp_path, body):
    # Arrange
    from figrecipe._api._data_resolver import _read_csv_with_numpy

    csv = tmp_path / "empty.csv"
    csv.write_text(f"time,value\n{body}", encoding="utf-8")

    # Act
    table = _read_csv_with_numpy(str(csv))

    # Assert
    assert (table["header"], table["data"].shape) == (["time", "value"], (0, 2))
