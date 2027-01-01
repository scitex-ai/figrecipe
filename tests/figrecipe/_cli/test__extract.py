"""Exercise extraction from figures saved through the public API."""

import json
from unicodedata import normalize

import matplotlib.pyplot as plt
import numpy as np
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


@pytest.fixture
def two_panel_recipe(tmp_path):
    fig, axes = fr.subplots(1, 2, panel_labels=False)
    try:
        axes[0].plot([0, 1], [4, 7], id="trace")
        axes[1].plot([0, 1], [9, 11], id="trace")
        path = tmp_path / "figure.yaml"
        fig.save_recipe(path)
        return path
    finally:
        plt.close(fig.fig)


@pytest.mark.parametrize(
    ("axes_key", "values"), [("ax_0_0", [4, 7]), ("r0c1", [9, 11])]
)
def test_extract_selects_subplot_before_matching_trace_ids(
    tmp_path, two_panel_recipe, axes_key, values
):
    # Arrange
    output = tmp_path / "selected"
    # Act
    result = CliRunner().invoke(
        main,
        [
            "extract",
            str(two_panel_recipe),
            "--axes",
            axes_key,
            "-f",
            "json",
            "-o",
            str(output),
        ],
    )
    exported = {
        file.name: json.loads(file.read_text()) for file in output.glob("*.json")
    }
    # Assert
    assert (result.exit_code, exported) == (
        0,
        {"trace.json": {"x": [0, 1], "y": values}},
    )


def test_extract_lists_available_axes_for_unknown_key(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "--axes", "r7c2", "-o", str(output)]
    )
    # Assert
    assert (
        result.exit_code,
        "Unknown axes 'r7c2'" in result.output,
        "r0c0, r0c1" in result.output,
        output.exists(),
    ) == (1, True, True, False)


@pytest.fixture
def backing_file_conflict(tmp_path, request):
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="line")
        ax.plot([0, 5], [2, 9], id="line_x")
        fig.save_recipe(recipe)
    finally:
        plt.close(fig.fig)
    inputs = tmp_path / "figure_data"
    backing = inputs / "line_x.csv"
    original = backing.read_bytes()
    destination = inputs
    options = []
    if request.param == "hard-link":
        destination = tmp_path / "linked"
        destination.mkdir()
        (destination / backing.name).hardlink_to(backing)
        options = ["-o", str(destination)]
    return recipe, backing, original, destination, options


@pytest.mark.parametrize(
    "backing_file_conflict", ["default", "hard-link"], indirect=True
)
def test_extract_refuses_to_overwrite_a_recipe_data_file(
    tmp_path, backing_file_conflict
):
    # Arrange
    recipe, backing, original, destination, options = backing_file_conflict
    export = tmp_path / "extracted"

    # Act
    runner = CliRunner()
    blocked = runner.invoke(main, ["extract", str(recipe), *options])
    partial_output = (destination / "line.csv").exists()
    alternate = runner.invoke(main, ["extract", str(recipe), "-o", str(export)])
    result = export / "line_x.csv"

    # Assert
    assert (
        blocked.exit_code,
        str(destination / backing.name) in blocked.output,
        "--output" in blocked.output,
        backing.read_bytes(),
        partial_output,
        alternate.exit_code,
        result.read_text(encoding="utf-8") if result.exists() else None,
    ) == (2, True, True, original, False, 0, "x,y\n0,2\n5,9\n"), (
        blocked.output + alternate.output
    )


def test_extract_refuses_to_overwrite_single_csv_backing_data(tmp_path):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="figure")
        fig.save_recipe(recipe, csv_format="single")
    finally:
        plt.close(fig.fig)
    backing = recipe.with_suffix(".csv")
    original = backing.read_bytes()

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), "-o", str(tmp_path)])

    # Assert
    assert (
        result.exit_code,
        str(backing) in result.output,
        backing.read_bytes(),
    ) == (2, True, original), result.output


def test_extract_npz_keeps_ordinary_trace_keys(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"

    # Act
    result = CliRunner().invoke(
        main,
        [
            "extract",
            str(two_panel_recipe),
            "--axes",
            "r0c0",
            "-f",
            "npz",
            "-o",
            str(output),
        ],
    )

    # Assert
    with np.load(output / "trace.npz", allow_pickle=False) as archive:
        exported = {key: archive[key].tolist() for key in archive.files}
    assert (result.exit_code, exported) == (0, {"x": [0, 1], "y": [4, 7]})


def test_extract_keeps_repeated_trace_ids_across_panels(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "selected"

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(output)]
    )
    exported = {
        file.name: json.loads(file.read_text(encoding="utf-8"))
        for file in output.glob("*.json")
    }

    # Assert
    assert (result.exit_code, exported) == (
        0,
        {
            "trace.json": {"x": [0, 1], "y": [4, 7]},
            "trace-2.json": {"x": [0, 1], "y": [9, 11]},
        },
    )


def test_extract_does_not_rename_an_explicitly_suffixed_trace(tmp_path):
    # Arrange
    fig, axes = fr.subplots(1, 2, panel_labels=False)
    path = tmp_path / "figure.yaml"
    try:
        axes[0].plot([0, 1], [4, 7], id="trace")
        axes[1].plot([0, 1], [9, 11], id="trace")
        axes[1].plot([0, 1], [12, 14], id="trace-2")
        fig.save_recipe(path)
    finally:
        plt.close(fig.fig)

    # Act
    data = fr.extract_data(path)
    values = {name: series["y"].tolist() for name, series in data.items()}

    # Assert
    assert values == {"trace": [4, 7], "trace-3": [9, 11], "trace-2": [12, 14]}


@pytest.mark.parametrize("kind", ["default", "explicit", "parent"])
def test_extract_explains_blocked_output_directory(tmp_path, kind):
    # Arrange
    recipe = tmp_path / "figure.yaml"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(recipe, data_format="inline")
    finally:
        plt.close(fig.fig)
    occupied = tmp_path / "figure_data"
    occupied.write_bytes(b"existing file")
    output = occupied / "nested" if kind == "parent" else occupied
    options = [] if kind == "default" else ["--output", str(output)]

    # Act
    result = CliRunner().invoke(main, ["extract", str(recipe), *options])

    # Assert
    assert (
        result.exit_code,
        f"Could not create output directory '{output}'" in result.output,
        "Choose a different directory with --output." in result.output,
        occupied.read_bytes(),
        sorted(path.name for path in tmp_path.iterdir()),
    ) == (1, True, True, b"existing file", ["figure.yaml", "figure_data"])


@pytest.mark.parametrize("export_format", ["csv", "json", "npz"])
@pytest.mark.parametrize("blocked_stem", ["trace", "trace-2"])
def test_extract_identifies_blocked_output_file(
    tmp_path, two_panel_recipe, export_format, blocked_stem
):
    # Arrange
    output = tmp_path / "selected"
    blocked = output / f"{blocked_stem}.{export_format}"
    blocked.mkdir(parents=True)
    marker = blocked / "keep"
    marker.write_bytes(b"existing data")
    other_stem = "trace-2" if blocked_stem == "trace" else "trace"
    other = output / f"{other_stem}.{export_format}"
    other.write_bytes(b"previous export")

    # Act
    result = CliRunner().invoke(
        main,
        ["extract", str(two_panel_recipe), "-f", export_format, "-o", str(output)],
    )

    # Assert
    assert (
        result.exit_code,
        f"Could not write extracted data to '{blocked}' (is a directory)."
        in result.output,
        "Choose a different directory with --output." in result.output,
        "Extracted:" in result.output or "Data saved to:" in result.output,
        marker.read_bytes(),
        other.read_bytes(),
    ) == (1, True, True, False, b"existing data", b"previous export")


@pytest.mark.parametrize("export_format", ["csv", "json", "npz"])
def test_extract_keeps_existing_default_export(
    tmp_path, two_panel_recipe, export_format
):
    # Arrange
    output = tmp_path / "figure_data"
    output.mkdir(exist_ok=True)
    occupied = output / f"trace-2.{export_format}"
    occupied.write_bytes(b"existing export")

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", export_format]
    )

    # Assert
    assert (
        result.exit_code,
        str(occupied) in result.output,
        "--output" in result.output,
        occupied.read_bytes(),
        (output / f"trace.{export_format}").exists(),
    ) == (1, True, True, b"existing export", False)


@pytest.fixture
def default_export_symlink(tmp_path, request):
    expected = request.param
    output = tmp_path / "figure_data"
    output.mkdir(exist_ok=True)
    target = tmp_path / "other report.json"
    if expected is not None:
        target.write_bytes(expected)
    link = output / "trace.json"
    link.symlink_to(target)
    return link, target, expected


@pytest.mark.parametrize(
    "default_export_symlink",
    [None, b"other report"],
    ids=["dangling", "existing"],
    indirect=True,
)
def test_extract_keeps_target_of_default_output_symlink(
    two_panel_recipe, default_export_symlink
):
    # Arrange
    link, target, expected = default_export_symlink

    # Act
    result = CliRunner().invoke(main, ["extract", str(two_panel_recipe), "-f", "json"])

    # Assert
    content = target.read_bytes() if target.is_file() else None
    assert (result.exit_code, link.is_symlink(), content) == (
        1,
        True,
        expected,
    )


def test_extract_replaces_export_in_explicit_directory(tmp_path, two_panel_recipe):
    # Arrange
    output = tmp_path / "chosen"
    output.mkdir()
    existing = output / "trace.json"
    existing.write_bytes(b"old report")

    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(output)]
    )

    # Assert
    actual = json.loads(existing.read_text(encoding="utf-8"))
    assert (result.exit_code, actual) == (0, {"x": [0, 1], "y": [4, 7]})


@pytest.mark.parametrize(
    "first,second",
    [("Trace", "trace"), ("caf\u00e9", "cafe\u0301")],
    ids=["case", "unicode"],
)
def test_extract_keeps_portable_filenames_distinct(tmp_path, first, second):
    # Arrange
    source = tmp_path / "figure.yaml"
    output = tmp_path / "exports"
    fig, ax = fr.subplots(panel_labels=False)
    try:
        ax.plot([0, 1], [4, 7], id=first)
        ax.plot([0, 1], [9, 11], id=second)
        ax.plot([0, 1], [12, 14], id=f"{first}-2")
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(source), "-f", "json", "-o", str(output)]
    )
    exported = {
        normalize("NFC", path.stem): json.loads(path.read_text(encoding="utf-8"))["y"]
        for path in output.glob("*.json")
    }
    # Assert
    assert (result.exit_code, exported, f"{second}-3.json" in result.output) == (
        0,
        {
            normalize("NFC", first): [4, 7],
            normalize("NFC", f"{second}-3"): [9, 11],
            normalize("NFC", f"{first}-2"): [12, 14],
        },
        True,
    )


@pytest.mark.parametrize("trace_id", ["rate/s", r"rate\s", "rate:s"])
def test_extract_maps_trace_labels_to_flat_filenames(tmp_path, trace_id):
    # Arrange
    source = tmp_path / "figure.yaml"
    output = tmp_path / "exports"
    fig, ax = fr.subplots(panel_labels=False)
    try:
        ax.plot([0, 1], [4, 7], id=trace_id)
        ax.plot([0, 1], [9, 11], id="rate-s")
        fig.save_recipe(source)
    finally:
        plt.close(fig.fig)
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(source), "-f", "json", "-o", str(output)]
    )
    exports = {
        path.name: json.loads(path.read_text(encoding="utf-8"))["y"]
        for path in output.iterdir()
    }
    # Assert
    assert (
        result.exit_code,
        exports,
        f"{trace_id} -> rate-s-2.json" in result.output,
    ) == (
        0,
        {"rate-s-2.json": [4, 7], "rate-s.json": [9, 11]},
        True,
    )


def test_extract_rejects_hardlinked_trace_outputs(tmp_path, two_panel_recipe):
    # Arrange
    first = tmp_path / "trace.json"
    first.write_bytes(b"existing export")
    second = tmp_path / "trace-2.json"
    second.hardlink_to(first)
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(tmp_path)]
    )
    # Assert
    assert (
        result.exit_code,
        "Export paths refer to the same file" in result.output,
        first.read_bytes(),
        second.samefile(first),
    ) == (2, True, b"existing export", True)


def test_extract_rejects_two_links_to_the_same_missing_file(tmp_path, two_panel_recipe):
    # Arrange
    missing = tmp_path / "new-report.json"
    (tmp_path / "trace.json").symlink_to(missing)
    (tmp_path / "trace-2.json").symlink_to(missing)
    # Act
    result = CliRunner().invoke(
        main, ["extract", str(two_panel_recipe), "-f", "json", "-o", str(tmp_path)]
    )
    # Assert
    assert (
        result.exit_code,
        "Export paths refer to the same file" in result.output,
        missing.exists(),
    ) == (2, True, False)


@pytest.mark.parametrize("source_kind", ["image", "directory", "zip"])
def test_python_extract_reads_the_saved_plot_from_supported_sources(
    tmp_path, source_kind
):
    # Arrange
    from shutil import make_archive

    bundle = tmp_path / "bundle"
    bundle.mkdir()
    image = bundle / "recipe.png"
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fr.save(fig, image, validate=False, verbose=False)
    finally:
        plt.close(fig.fig)
    archive = make_archive(str(tmp_path / "packed"), "zip", root_dir=bundle)
    source = {"image": image, "directory": bundle, "zip": archive}[source_kind]

    # Act
    data = fr.extract_data(source)

    # Assert
    assert json.loads(json.dumps(data, default=np.ndarray.tolist)) == {
        "trace": {"x": [0, 1], "y": [4, 7]}
    }


def test_extract_names_invalid_yaml_inside_a_bundle_directory(tmp_path):
    # Arrange
    directory = tmp_path / "bundle"
    directory.mkdir()
    recipe = directory / "saved.yml"
    recipe.write_text("[]\n")

    # Act
    result = CliRunner().invoke(main, ["extract", str(directory)])

    # Assert
    assert (result.exit_code, f"'{recipe}'" in result.output) == (1, True), (
        result.output
    )
