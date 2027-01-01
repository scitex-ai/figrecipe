"""Exercise extract and info with real directories and archive recipes."""

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from click.testing import CliRunner

import figrecipe as fr
from figrecipe._cli import main


def test_extract_zip_help_example_writes_the_documented_default(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2], [3, 7], id="line")
        bundle = fr.save_bundle(fig, tmp_path / "figure.plt.zip")
    finally:
        plt.close(fig.fig)
    runner = CliRunner()
    destination = tmp_path / "figure.plt_data" / "line.csv"

    # Act
    help_result = runner.invoke(main, ["extract", "--help"])
    result = runner.invoke(main, ["extract", str(bundle)])
    with destination.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))

    # Assert
    assert (
        result.exit_code,
        rows,
        help_result.exit_code,
        "figrecipe extract figure.plt.zip" in help_result.output,
        f"{destination.parent.name}/" in help_result.output,
        "Existing exports there may be replaced when you set --output."
        in " ".join(help_result.output.split()),
    ) == (0, [{"x": "0", "y": "3"}, {"x": "2", "y": "7"}], 0, True, True, True), (
        result.output,
        help_result.output,
    )


@pytest.mark.parametrize(
    ("filename", "directory"),
    [("recipe.yaml", "chart.v1"), ("recipe.yml", "chart.yaml")],
)
def test_extract_accepts_bundle_directory_with_recipe_and_backing_data(
    tmp_path, filename, directory
):
    # Arrange
    bundle = tmp_path / directory
    bundle.mkdir()
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(bundle / filename)
    finally:
        plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(main, ["extract", str(bundle), "-f", "json"])
    target = tmp_path / f"{directory}_data" / "trace.json"
    data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None

    # Assert
    assert (result.exit_code, data) == (0, {"x": [0, 1], "y": [4, 7]}), result.output


def test_extract_reports_missing_recipe_in_bundle_directory(tmp_path):
    # Arrange
    bundle = tmp_path / "empty_bundle"
    bundle.mkdir()

    # Act
    result = CliRunner().invoke(main, ["extract", str(bundle)])

    # Assert
    assert (
        result.exit_code,
        f"No recipe found in directory {bundle}." in result.output,
        (tmp_path / "empty_bundle_data").exists(),
    ) == (1, True, False)


def test_recipe_commands_read_yaml_and_backing_data_from_shared_zip(tmp_path):
    # Arrange
    from pathlib import Path
    from zipfile import ZipFile

    fig, ax = fr.subplots()
    try:
        ax.plot([0, 2, 4], [3, 7, 9], id="trace")
        bundle = fr.save_bundle(fig, tmp_path / "shared.figure.zip")
    finally:
        plt.close(fig.fig)
    original = bundle.read_bytes()
    with ZipFile(bundle) as archive:
        members = [Path(name) for name in archive.namelist()]

    # Act
    runner = CliRunner()
    info = runner.invoke(main, ["info", str(bundle), "--json"])
    extraction = runner.invoke(main, ["extract", str(bundle), "-f", "json"])
    target = tmp_path / "shared.figure_data" / "trace.json"
    metadata = json.loads(info.output) if info.exit_code == 0 else {}
    data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None

    # Assert
    assert (
        any(member.name == "recipe.yaml" for member in members),
        any("recipe_data" in member.parts for member in members),
        info.exit_code,
        [call["id"] for call in metadata.get("calls", [])],
        extraction.exit_code,
        data,
        bundle.read_bytes() == original,
    ) == (True, True, 0, ["trace"], 0, {"x": [0, 2, 4], "y": [3, 7, 9]}, True), (
        info.output + extraction.output
    )


@pytest.mark.parametrize("command", ["info", "extract"])
def test_recipe_commands_name_missing_recipe_in_legacy_zip(tmp_path, command):
    # Arrange
    from zipfile import ZipFile

    source = tmp_path / "legacy.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("spec.json", '{"axes": {}}')

    # Act
    result = CliRunner().invoke(main, [command, str(source)])

    # Assert
    assert (
        result.exit_code,
        "Expected recipe.yaml" in result.output,
        (tmp_path / "legacy_data").exists(),
    ) == (1, True, False), result.output


@pytest.mark.parametrize("command", ["info", "extract"])
def test_recipe_commands_name_source_zip_after_recipe_parse_failure(tmp_path, command):
    # Arrange
    from zipfile import ZipFile

    source = tmp_path / "incomplete.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("recipe.yaml", "title: An unrelated document")

    # Act
    result = CliRunner().invoke(main, [command, str(source)])

    # Assert
    assert (
        result.exit_code,
        str(source) in result.output,
        "Expected a FigRecipe YAML recipe" in result.output,
    ) == (1, True, True), result.output


@pytest.mark.parametrize(
    ("source_name", "recipe_name"),
    [
        ("chart recipe.yml", "chart recipe.yml"),
        ("chart bundle", "chart bundle/recipe.yaml"),
    ],
    ids=["file", "directory"],
)
def test_extract_identifies_malformed_yaml(tmp_path, source_name, recipe_name):
    # Arrange
    source = tmp_path / source_name
    recipe = tmp_path / recipe_name
    recipe.parent.mkdir(exist_ok=True)
    recipe.write_text("axes: [", encoding="utf-8")
    output = tmp_path / "extracted"

    # Act
    result = CliRunner().invoke(main, ["extract", str(source), "--output", str(output)])

    # Assert
    assert (
        result.exit_code,
        str(recipe) in result.output,
        "line 1" in result.output,
        output.exists(),
    ) == (1, True, True, False)


@pytest.mark.parametrize("source", [".", ".."])
def test_extract_uses_bundle_name_for_dot_directories(tmp_path, source):
    # Arrange
    bundle = tmp_path / "chart.v1"
    child = bundle / "subdir"
    child.mkdir(parents=True)
    fig, ax = fr.subplots()
    try:
        ax.plot([0, 1], [4, 7], id="trace")
        fig.save_recipe(bundle / "recipe.yaml")
    finally:
        plt.close(fig.fig)
    # Act
    result = subprocess.run(
        [sys.executable, "-m", "figrecipe", "extract", source, "-f", "json"],
        cwd=bundle if source == "." else child,
        env={**os.environ, "PYTHONPATH": str(Path(fr.__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=30,
    )
    exported = tmp_path / "chart.v1_data" / "trace.json"
    data = json.loads(exported.read_text()) if exported.is_file() else None
    # Assert
    assert (result.returncode, data) == (0, {"x": [0, 1], "y": [4, 7]}), result.stderr
