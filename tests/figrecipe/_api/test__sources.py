"""The source line: from the recorded origin or not at all."""

import json

import pytest

pytest.importorskip("scitex_sdk.origins")

from figrecipe._api._sources import NONE_NAMED, find_sources, wrap_to_width


@pytest.fixture
def project(tmp_path):
    def material(name, text=None):
        folder = tmp_path / "data" / name
        folder.mkdir(parents=True)
        (folder / "v.csv").write_text("month,ratio\n2026-01,1.1\n2026-02,1.2\n")
        if text:
            (folder / "source.json").write_text(json.dumps({"origin": {"text": text}}))
        return f"data/{name}/v.csv"

    material.root = tmp_path
    return material


def test_recorded_origins_make_one_line_and_each_stands_once(project):
    # Arrange
    files = [project("a", "静岡労働局"), project("b", "静岡県"), project("c", "静岡県")]
    # Act
    found = find_sources(files, project.root)
    # Assert
    assert (found.line, [entry["file"] for entry in found.found], found.report) == (
        "出典：静岡労働局、静岡県",
        files,
        "drawn under the figure: 出典：静岡労働局、静岡県",
    )


@pytest.mark.parametrize(
    "text, line",
    [
        ("Labour Bureau", "Source: Labour Bureau"),
        ("Source: Labour Bureau", "Source: Labour Bureau"),
        ("出所：静岡県", "出所：静岡県"),
    ],
)
def test_a_line_is_labelled_once(project, text, line):
    # Arrange
    name = project("a", text)
    # Act
    found = find_sources([name], project.root)
    # Assert
    assert found.line == line


def test_a_file_without_an_origin_gets_no_line(project):
    # Arrange
    name = project("a")
    # Act
    found = find_sources([name], project.root)
    # Assert
    assert found.line == ""


@pytest.mark.parametrize(
    "words", ["no origin is recorded for data/a/v.csv", "do not make one up"]
)
def test_the_caller_is_told_of_a_file_without_an_origin(project, words):
    # Arrange
    name = project("a")
    # Act
    found = find_sources([name], project.root)
    # Assert
    assert words in found.report


def test_what_is_no_file_of_the_project_is_said(project, tmp_path_factory):
    # Arrange
    other = tmp_path_factory.mktemp("other") / "v.csv"
    other.write_text("x")
    # Act
    found = find_sources(["data/none.csv", "../v.csv", str(other)], project.root)
    # Assert
    assert (
        found.line,
        len(found.missing),
        "not a file of this project" in found.report,
    ) == ("", 3, True)


def test_an_absolute_name_inside_the_project_is_found(project):
    # Arrange
    name = project("a", "Labour Bureau")
    # Act
    found = find_sources([str(project.root / name), None, ""], project.root)
    # Assert
    assert found.found == [{"file": name, "text": "Labour Bureau"}]


def test_nothing_named_is_said_with_what_to_do():
    # Arrange
    nothing = []
    # Act
    found = find_sources(nothing)
    # Assert
    assert found.report == NONE_NAMED


LONG = [
    "出典：" + "静岡労働局" * 12,
    "Source: " + "Labour Bureau " * 12,
    "https://example.org/" + "a" * 200,
    "short",
]


@pytest.mark.parametrize("text", LONG)
def test_a_long_line_loses_nothing(text):
    # Arrange
    letters = "".join(text.split())
    # Act
    lines = wrap_to_width(text, 120, 6)
    # Assert
    assert "".join(lines.split()) == letters


@pytest.mark.parametrize("text", LONG)
def test_a_long_line_is_broken_to_the_width(text):
    # Arrange
    most = 40
    # Act
    lines = wrap_to_width(text, 120, 6).split("\n")
    # Assert
    assert max(map(len, lines)) <= most
