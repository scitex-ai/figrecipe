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
    files = [project("a", "静岡労働局"), project("b", "静岡県"), project("c", "静岡県")]
    found = find_sources(files, project.root)
    assert found.line == "出典：静岡労働局、静岡県"
    assert [entry["file"] for entry in found.found] == files
    assert found.report == "drawn under the figure: 出典：静岡労働局、静岡県"


@pytest.mark.parametrize(
    "text, line",
    [
        ("Labour Bureau", "Source: Labour Bureau"),
        ("Source: Labour Bureau", "Source: Labour Bureau"),
        ("出所：静岡県", "出所：静岡県"),
    ],
)
def test_a_line_is_labelled_once(project, text, line):
    assert find_sources([project("a", text)], project.root).line == line


def test_a_file_without_an_origin_gets_no_line_and_the_caller_is_told(project):
    found = find_sources([project("a")], project.root)
    assert found.line == "" and "no origin is recorded for data/a/v.csv" in found.report
    assert "do not make one up" in found.report


def test_what_is_no_file_of_the_project_is_said(project, tmp_path_factory):
    other = tmp_path_factory.mktemp("other") / "v.csv"
    other.write_text("x")
    found = find_sources(["data/none.csv", "../v.csv", str(other)], project.root)
    assert found.line == "" and len(found.missing) == 3
    assert "not a file of this project" in found.report


def test_an_absolute_name_inside_the_project_is_found(project):
    name = project("a", "Labour Bureau")
    found = find_sources([str(project.root / name), None, ""], project.root)
    assert found.found == [{"file": name, "text": "Labour Bureau"}]


def test_nothing_named_is_said_with_what_to_do():
    assert find_sources([]).report == NONE_NAMED and "source_files" in NONE_NAMED


@pytest.mark.parametrize(
    "text",
    ["出典：" + "静岡労働局" * 12, "Source: " + "Labour Bureau " * 12, "https://example.org/" + "a" * 200, "short"],
)
def test_a_long_line_is_broken_and_nothing_is_lost(text):
    lines = wrap_to_width(text, 120, 6).split("\n")
    assert "".join("".join(lines).split()) == "".join(text.split())
    assert all(len(line) <= 40 for line in lines)
