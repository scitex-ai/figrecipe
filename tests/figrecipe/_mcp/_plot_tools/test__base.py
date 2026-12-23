"""What every plot tool shares: the source line, as an MCP client gets it."""

import asyncio
import inspect
import json
from pathlib import Path

import pytest

pytest.importorskip("fastmcp")
pytest.importorskip("scitex_sdk.origins")

XY = {"x": [1, 2, 3], "y": [3, 1, 2]}


@pytest.fixture
def project(tmp_path, monkeypatch):
    folder = tmp_path / "data/jobs"
    folder.mkdir(parents=True)
    (folder / "v.csv").write_text("month,ratio\n1,1.1\n2,1.2\n3,1.0\n")
    (folder / "source.json").write_text(json.dumps({"origin": {"text": "Labour $1$ Bureau"}}))
    (tmp_path / "own.csv").write_text("month,ratio\n1,1\n2,2\n")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def call(tool, **arguments):
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    async def run():
        async with Client(mcp) as client:
            return (await client.call_tool(tool, {"output_path": "f.png", **arguments})).data

    return asyncio.run(run())


def texts_drawn_again(result):
    import figrecipe as fr

    figure, _ = fr.reproduce(result["recipe_path"])
    return [text.get_text() for text in getattr(figure, "_fig", figure).texts]


def test_a_figure_from_a_file_has_its_source_without_being_asked(project):
    result = call("plt_line", x="month", y="ratio", data_file="data/jobs/v.csv")
    assert result["sources"] == "drawn under the figure: Source: Labour $1$ Bureau"
    assert texts_drawn_again(result) == [r"Source: Labour \$1\$ Bureau"]


def test_inline_numbers_get_the_source_of_the_file_named(project):
    result = call("plt_bar", x=["a", "b"], height=[1, 2], source_files=["data/jobs/v.csv"])
    assert "Labour" in result["sources"] and len(texts_drawn_again(result)) == 1


def test_nothing_named_still_draws_and_says_what_to_do(project):
    result = call("plt_line", **XY)
    assert result["success"] and "call again with source_files" in result["sources"]
    assert texts_drawn_again(result) == []


def test_a_file_without_an_origin_is_said_and_nothing_is_drawn(project):
    result = call("plt_line", x="month", y="ratio", data_file="own.csv")
    assert "no origin is recorded for own.csv" in result["sources"]
    assert texts_drawn_again(result) == []


def test_the_caption_and_the_source_survive_saving_the_figure_again(project):
    import yaml

    import figrecipe as fr

    result = call("plt_line", **XY, caption="Three months", source_files=["data/jobs/v.csv"])
    figure, _ = fr.reproduce(result["recipe_path"])
    _, again, *_ = fr.save(figure, project / "again.png", validate=False)
    recipe = yaml.safe_load(Path(again).read_text())
    assert [text["s"] for text in recipe["figure"]["texts"]] == ["Three months", r"Source: Labour \$1\$ Bureau"]
    assert recipe["metadata"]["sources"] == [{"file": "data/jobs/v.csv", "text": "Labour $1$ Bureau"}]


def test_every_tool_with_a_caption_takes_source_files():
    from figrecipe._mcp.server import mcp

    tools = asyncio.run(mcp.list_tools())
    captioned = [tool for tool in tools if "caption" in tool.parameters.get("properties", {}) and tool.name.startswith(("plt_", "fr_")) and tool.name != "plt_compose"]
    assert len(captioned) > 50
    assert [tool.name for tool in captioned if "source_files" not in tool.parameters["properties"]] == []


def test_a_free_spec_has_the_sources_of_its_files_and_cannot_bring_its_own(project):
    plot = {"type": "line", "x": "month", "y": "ratio", "data_file": "data/jobs/v.csv"}
    spec = {"figure": {"nrows": 1, "ncols": 2}, "sources": "Made up", "axes": [{"row": 0, "col": c, "plots": [plot]} for c in (0, 1)]}
    result = call("plt_plot", spec=spec)
    assert result["sources"] == "drawn under the figure: Source: Labour $1$ Bureau"
    assert texts_drawn_again(result) == [r"Source: Labour \$1\$ Bureau"]


def test_a_composed_figure_keeps_the_caption_and_each_source_once(project):
    import yaml

    for name in ("a.png", "b.png"):
        call("plt_line", x="month", y="ratio", data_file="data/jobs/v.csv", output_path=name)
    call("plt_line", **XY, output_path="c.png")
    result = call("plt_compose", sources=["a.yaml", "b.png", "c.png"], output_path="all.png", caption="Three panels")
    assert result["sources"].startswith("drawn under the figure: Source: Labour $1$ Bureau. no origin is recorded for c.png")
    recipe = yaml.safe_load(Path(result["recipe_path"]).read_text())
    drawn = " ".join(text["s"] for text in recipe["figure"]["texts"])
    assert drawn.count("Labour") == 1 and "Three panels" in drawn + str(recipe.get("metadata"))
    assert recipe["metadata"]["sources"] == [{"file": "data/jobs/v.csv", "text": "Labour $1$ Bureau"}]


def _panel_sizes(path):
    import yaml

    axes = yaml.safe_load(Path(path).read_text())["axes"]
    return [tuple(round(v, 2) for v in axis["bbox_uncropped"][2:]) for axis in axes.values()]


@pytest.mark.parametrize("kind", ["yaml", "png"])
def test_notes_below_a_panel_do_not_make_it_smaller_in_a_composed_figure(project, kind):
    """Compose writes one caption and one source line, so no panel keeps room for its own."""
    named = {"source_files": ["data/jobs/v.csv"]}
    for name, more in {"plain": {}, "noted": {**named, "caption": "Three months"}}.items():
        call("plt_line", **XY, **more, xlabel="x", ylabel="y", output_path=f"{name}.png")
    plain = call("plt_compose", sources=[f"plain.{kind}"] * 1 + [f"noted.{kind}"], output_path="two.png")
    first, second = _panel_sizes(plain["recipe_path"])
    assert first == pytest.approx(second, abs=0.02)


def test_the_shared_builder_is_documented():
    from figrecipe._mcp._plot_tools import _base

    assert "source_files" in inspect.getdoc(_base._create)
