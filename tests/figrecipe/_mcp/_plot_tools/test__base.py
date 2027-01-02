"""What every plot tool shares: the source line, as an MCP client gets it."""

import asyncio
import inspect
import json
import os
from pathlib import Path

import pytest

pytest.importorskip("fastmcp")
pytest.importorskip("scitex_sdk.origins")

XY = {"x": [1, 2, 3], "y": [3, 1, 2]}


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "data/jobs"
    folder.mkdir(parents=True)
    (folder / "v.csv").write_text("month,ratio\n1,1.1\n2,1.2\n3,1.0\n")
    (folder / "source.json").write_text(
        json.dumps({"origin": {"text": "Labour $1$ Bureau"}})
    )
    (tmp_path / "own.csv").write_text("month,ratio\n1,1\n2,2\n")
    before = os.getcwd()
    os.chdir(tmp_path)  # the tools take the working folder as the project
    yield tmp_path
    os.chdir(before)


def call(tool, **arguments):
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    async def run():
        async with Client(mcp) as client:
            return (
                await client.call_tool(tool, {"output_path": "f.png", **arguments})
            ).data

    return asyncio.run(run())


def texts_drawn_again(result):
    import figrecipe as fr

    figure, _ = fr.reproduce(result["recipe_path"])
    return [text.get_text() for text in getattr(figure, "_fig", figure).texts]


DRAWN = "drawn under the figure: Source: Labour $1$ Bureau"
LINE = r"Source: Labour \$1\$ Bureau"
ORIGIN = [{"file": "data/jobs/v.csv", "text": "Labour $1$ Bureau"}]


def test_a_figure_from_a_file_has_its_source_without_being_asked(project):
    # Arrange
    table = {"x": "month", "y": "ratio", "data_file": "data/jobs/v.csv"}
    # Act
    result = call("plt_line", **table)
    # Assert
    assert (result["sources"], texts_drawn_again(result)) == (DRAWN, [LINE])


def test_inline_numbers_get_the_source_of_the_file_named(project):
    # Arrange
    bars = {"x": ["a", "b"], "height": [1, 2], "source_files": ["data/jobs/v.csv"]}
    # Act
    result = call("plt_bar", **bars)
    # Assert
    assert (result["sources"], texts_drawn_again(result)) == (DRAWN, [LINE])


def test_nothing_named_still_draws_and_says_what_to_do(project):
    # Arrange
    advice = "call again with source_files"
    # Act
    result = call("plt_line", **XY)
    # Assert
    assert (
        result["success"],
        advice in result["sources"],
        texts_drawn_again(result),
    ) == (True, True, [])


def test_a_file_without_an_origin_is_said_and_nothing_is_drawn(project):
    # Arrange
    words = "no origin is recorded for own.csv"
    # Act
    result = call("plt_line", x="month", y="ratio", data_file="own.csv")
    # Assert
    assert (words in result["sources"], texts_drawn_again(result)) == (True, [])


def test_the_caption_and_the_source_survive_saving_the_figure_again(project):
    # Arrange
    import yaml

    import figrecipe as fr

    named = {"caption": "Three months", "source_files": ["data/jobs/v.csv"]}
    figure, _ = fr.reproduce(call("plt_line", **XY, **named)["recipe_path"])
    # Act
    _, again, *_ = fr.save(figure, project / "again.png", validate=False)
    # Assert
    recipe = yaml.safe_load(Path(again).read_text())
    assert (
        [text["s"] for text in recipe["figure"]["texts"]],
        recipe["metadata"]["sources"],
    ) == (["Three months", LINE], ORIGIN)


@pytest.fixture
def captioned_tools():
    pytest.importorskip("fastmcp")
    from figrecipe._mcp.server import mcp

    return {
        tool.name: tool.parameters["properties"]
        for tool in asyncio.run(mcp.list_tools())
        if "caption" in tool.parameters.get("properties", {})
        and tool.name.startswith(("plt_", "fr_"))
        and tool.name != "plt_compose"
    }


def test_there_are_many_tools_with_a_caption(captioned_tools):
    # Arrange
    least = 50
    # Act
    found = len(captioned_tools)
    # Assert
    assert found > least


def test_every_tool_with_a_caption_takes_source_files(captioned_tools):
    # Arrange
    wanted = "source_files"
    # Act
    without = [name for name, takes in captioned_tools.items() if wanted not in takes]
    # Assert
    assert without == []


def test_a_free_spec_has_the_sources_of_its_files_and_cannot_bring_its_own(project):
    # Arrange
    plot = {"type": "line", "x": "month", "y": "ratio", "data_file": "data/jobs/v.csv"}
    spec = {
        "figure": {"nrows": 1, "ncols": 2},
        "sources": "Made up",
        "axes": [{"row": 0, "col": c, "plots": [plot]} for c in (0, 1)],
    }
    # Act
    result = call("plt_plot", spec=spec)
    # Assert
    assert (result["sources"], texts_drawn_again(result)) == (DRAWN, [LINE])


@pytest.mark.parametrize("repeat", [False, True])
def test_a_composed_figure_keeps_the_caption_and_each_source_once(project, repeat):
    # Arrange
    import yaml

    table = {"x": "month", "y": "ratio", "data_file": "data/jobs/v.csv"}
    for name in ("a.png", "b.png"):
        call("plt_line", **table, output_path=name)
    call("plt_line", **XY, output_path="c.png")
    panels = ["a.yaml", "b.png", "c.png"] + (["a.yaml"] if repeat else [])
    # Act
    result = call(
        "plt_compose", sources=panels, output_path="all.png", caption="Overview"
    )
    rebuilt = call(
        "plt_compose",
        sources=result["layout_spec"]["panels"],
        output_path="rebuilt.png",
        caption="Overview",
    )
    # Assert
    recipe = yaml.safe_load(Path(result["recipe_path"]).read_text())
    drawn = " ".join(text["s"] for text in recipe["figure"]["texts"])
    told = f"{DRAWN}. no origin is recorded for c.png"
    assert (
        result["sources"].startswith(told),
        drawn.count("Labour"),
        "Overview" in drawn + str(recipe.get("metadata")),
        recipe["metadata"]["sources"],
        len(recipe["axes"]),
        rebuilt["layout_spec"],
    ) == (True, 1, True, ORIGIN, len(panels), result["layout_spec"])


def test_a_composed_image_carries_its_yml_companion_attribution(project):
    # Arrange
    table = {"x": "month", "y": "ratio", "data_file": "data/jobs/v.csv"}
    call("plt_line", **table, output_path="attributed.yml")

    # Act
    result = call(
        "plt_compose",
        sources=["attributed.png", "attributed.png"],
        output_path="combined.png",
    )

    # Assert
    assert (result["sources"], texts_drawn_again(result)) == (DRAWN, [LINE])


def _panel_sizes(path):
    import yaml

    axes = yaml.safe_load(Path(path).read_text())["axes"]
    return [
        tuple(round(v, 2) for v in axis["bbox_uncropped"][2:]) for axis in axes.values()
    ]


@pytest.mark.parametrize("kind", ["yaml", "png"])
def test_notes_below_a_panel_do_not_make_it_smaller_in_a_composed_figure(project, kind):
    """Compose writes one caption and one source line, so no panel keeps room for its own."""
    # Arrange
    named = {"source_files": ["data/jobs/v.csv"]}
    for name, more in {
        "plain": {},
        "noted": {**named, "caption": "Three months"},
    }.items():
        call(
            "plt_line", **XY, **more, xlabel="x", ylabel="y", output_path=f"{name}.png"
        )
    panels = [f"plain.{kind}", f"noted.{kind}"]
    # Act
    both = call("plt_compose", sources=panels, output_path="two.png")
    # Assert
    first, second = _panel_sizes(both["recipe_path"])
    assert first == pytest.approx(second, abs=0.02)


def test_the_shared_builder_is_documented():
    # Arrange
    from figrecipe._mcp._plot_tools import _base

    # Act
    text = inspect.getdoc(_base._create)
    # Assert
    assert "source_files" in text


# ── statistical results: a bracket stands over the groups that were compared ──

BARS = {"x": ["A", "B", "C"], "height": [1, 1.1, 3]}


def bracket_middles(result):
    import figrecipe as fr

    _, axes = fr.reproduce(result["recipe_path"])
    return [text.get_position()[0] for text in axes.texts]


def bracket_texts(result):
    import figrecipe as fr

    _, axes = fr.reproduce(result["recipe_path"])
    return [text.get_text() for text in axes.texts]


@pytest.mark.parametrize(
    "keys", [("group1", "group2"), ("group_i", "group_j"), ("treatment", "control")]
)
def test_stats_results_stand_over_the_groups_they_name(project, keys):
    # Arrange
    pairs = [("A", "B"), ("A", "C"), ("B", "C")]
    results = [{**dict(zip(keys, pair)), "p_value": 0.01} for pair in pairs]
    # Act
    drawn = call("plt_bar", **BARS, stats_results=results)
    # Assert
    assert bracket_middles(drawn) == [0.5, 1.0, 1.5]


def test_stats_results_find_the_boxes_by_their_labels(project):
    # Arrange
    boxes = {"data": [[1, 2, 3], [2, 3, 4], [7, 8, 9]], "labels": ["A", "B", "C"]}
    results = [{"name": "A vs C", "p_value": 0.01}]
    # Act
    drawn = call("plt_boxplot", **boxes, stats_results=results)
    # Assert
    assert bracket_middles(drawn) == [2.0]


def test_given_places_of_a_stats_result_are_kept(project):
    # Arrange
    results = [{"name": "A vs B", "x1": 1, "x2": 2, "p_value": 0.01}]
    # Act
    drawn = call("plt_bar", **BARS, stats_results=results)
    # Assert
    assert bracket_middles(drawn) == [1.5]


def test_one_stats_result_without_groups_stands_over_the_first_two(project):
    # Arrange
    results = [{"p_value": 0.01}]
    # Act
    drawn = call("plt_bar", **BARS, stats_results=results)
    # Assert
    assert bracket_middles(drawn) == [0.5]


def test_several_stats_results_without_groups_are_refused(project):
    # Arrange
    results = [{"p_value": 0.01}, {"p_value": 0.02}]
    # Act
    # Assert
    with pytest.raises(Exception, match="does not say which groups"):
        call("plt_bar", **BARS, stats_results=results)


def test_a_stats_result_of_groups_that_are_not_drawn_is_refused(project):
    # Arrange
    results = [{"name": "A vs Z", "p_value": 0.01}]
    # Act
    # Assert
    with pytest.raises(Exception, match="not on the x axis"):
        call("plt_bar", **BARS, stats_results=results)


def test_stats_results_show_the_adjusted_p_value(project):
    # Arrange
    posthoc = {"group1": "A", "group2": "B", "p_value": 0.016, "p_adj": 0.071}
    # Act
    drawn = call("plt_bar", **BARS, stats_results=[{**posthoc, "style": "p_value"}])
    # Assert
    assert bracket_texts(drawn) == [r"$\it{p}$ = 0.071"]


def test_stats_results_draw_no_star_against_the_verdict(project):
    # Arrange
    results = [{"name": "A vs B", "p_value": 0.03, "reject": False}]
    # Act
    drawn = call("plt_bar", **BARS, stats_results=results)
    # Assert
    assert bracket_texts(drawn) == ["n.s."]


def test_a_stats_result_without_a_p_value_is_refused(project):
    # Arrange
    results = [{"name": "A vs B", "statistic": 2.0}]
    # Act
    # Assert
    with pytest.raises(Exception, match="has no p value"):
        call("plt_bar", **BARS, stats_results=results)


def test_a_stats_result_whose_adjusted_p_value_is_no_number_is_refused(project):
    # Arrange
    results = [{"name": "A vs B", "p_value": 0.01, "p_adj": float("nan")}]
    # Act
    # Assert
    with pytest.raises(Exception, match="holds no number as its adjusted p value"):
        call("plt_bar", **BARS, stats_results=results)
