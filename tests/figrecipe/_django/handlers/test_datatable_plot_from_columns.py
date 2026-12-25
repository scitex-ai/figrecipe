#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""datatable/plot builds a figure from columns of the imported CSV.

The Data pane's Plot button sends only the plot type and column names; the
values come from the table the editor kept at import, so the plot lands in
the recipe like any other call and exports with it.
"""

import json
import os

import matplotlib

matplotlib.use("Agg")

import pytest

import figrecipe as fr
from figrecipe._django.services import EditorState

django = pytest.importorskip("django")


@pytest.fixture(scope="module")
def _django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()


class _PostRequest:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode()


class _GetRequest:
    GET = {}


_CSV = "subject,time,signal\na,0,1.5\nb,1,2.5\nc,2,4.0"
_LINE_REQUEST = {"plot_type": "line", "x": "time", "columns": ["signal"]}
_LINE_XY = [[0.0, 1.5], [1.0, 2.5], [2.0, 4.0]]


def _imported(editor):
    from figrecipe._django.handlers.datatable import handle_datatable_import

    handle_datatable_import(_PostRequest({"content": _CSV, "format": "csv"}), editor)


def _plotted(editor):
    from figrecipe._django.handlers.datatable import handle_datatable_plot

    _imported(editor)
    return handle_datatable_plot(_PostRequest(_LINE_REQUEST), editor)


def _plotted_editor(tmp_path):
    fig, _ = fr.subplots()
    editor = EditorState(fig=fig, recipe_path=tmp_path / "plotted.yaml")
    response = _plotted(editor)
    return editor, response


def test_plot_draws_named_columns_of_the_imported_csv(_django_ready):
    # Arrange
    from figrecipe._django.handlers.datatable import (
        handle_datatable_import,
        handle_datatable_plot,
    )

    fig, _ = fr.subplots()
    editor = EditorState(fig=fig)
    csv = "subject,time,signal\na,0,1.5\nb,1,2.5\nc,2,4.0"
    handle_datatable_import(_PostRequest({"content": csv, "format": "csv"}), editor)
    request = _PostRequest({"plot_type": "line", "x": "time", "columns": ["signal"]})
    # Act
    handle_datatable_plot(request, editor)
    # Assert
    assert editor.fig.flat[0].lines[0].get_xydata().tolist() == [
        [0.0, 1.5],
        [1.0, 2.5],
        [2.0, 4.0],
    ]


def test_plot_reports_a_successful_save(_django_ready, tmp_path):
    # Arrange
    editor, _ = _plotted_editor(tmp_path)
    # Act
    response = _plotted(editor)
    # Assert
    assert response.status_code == 200 and json.loads(response.content)["saved"] is True


def test_plot_writes_the_new_call_to_the_recipe_file(_django_ready, tmp_path):
    # Arrange
    # Act
    _plotted_editor(tmp_path)
    # Assert
    assert (tmp_path / "plotted.yaml").exists()


def test_plotted_recipe_replays_the_drawn_line(_django_ready, tmp_path):
    # Arrange
    # Act
    _plotted_editor(tmp_path)
    # Assert
    assert fr.reproduce(str(tmp_path / "plotted.yaml"))[0].flat[0].lines[
        0
    ].get_xydata().tolist() == _LINE_XY


def test_plot_refreshes_the_recipe_png(_django_ready, tmp_path):
    # Arrange
    # Act
    _plotted_editor(tmp_path)
    # Assert
    assert len((tmp_path / "plotted.png").read_bytes()) > 1000


def test_datatable_data_serves_element_data_map_for_record_calls(_django_ready):
    # Arrange: a recipe whose calls carry file-backed data
    from figrecipe._django.handlers.datatable import handle_datatable_data
    from figrecipe._django.services import _create_editor

    gallery = (
        __import__("pathlib").Path(__file__).parents[4]
        / "src"
        / "figrecipe"
        / "_django"
        / "gallery_templates"
        / "plot_bar.yaml"
    )
    editor = _create_editor(str(gallery))
    # Act
    payload = json.loads(handle_datatable_data(_GetRequest(), editor).content.decode())
    # Assert
    element_map = payload.get("element_data_map") or {}
    bar_keys = sorted(k for k in element_map if k.startswith("ax0_bar"))
    assert bar_keys and element_map[bar_keys[0]] == {
        "columns": ["bar_0_x", "bar_0_y"],
        "row_indices": list(range(len(payload["rows"]))),
    }


def test_datatable_data_links_ui_plotted_line_to_its_table_columns(
    _django_ready, tmp_path
):
    # Arrange
    from figrecipe._django.handlers.datatable import handle_datatable_data

    editor, _ = _plotted_editor(tmp_path)
    # Act
    payload = json.loads(handle_datatable_data(_GetRequest(), editor).content.decode())
    # Assert
    assert payload.get("element_data_map", {}).get("ax0_line0") == {
        "columns": ["time", "signal"],
        "row_indices": [0, 1, 2],
    }


@pytest.fixture
def _three_plots(_django_ready, tmp_path):
    """A figure that grew to three panels in the editor, and its recipe drawn again."""
    from figrecipe._django.handlers.datatable import handle_datatable_plot

    fig, _ = fr.subplots()
    editor = EditorState(fig=fig, recipe_path=tmp_path / "many.yaml")
    _imported(editor)
    for _ in range(3):
        handle_datatable_plot(_PostRequest(_LINE_REQUEST), editor)
    return fig, fr.reproduce(tmp_path / "many.yaml")[0]


def test_a_grown_figure_opens_again_in_its_size(_three_plots):
    # Arrange
    live, again = _three_plots
    # Act
    sizes = [tuple(fig.get_size_inches()) for fig in (live, again)]
    # Assert
    assert sizes[1] == pytest.approx(sizes[0])


def test_a_grown_figure_opens_again_with_its_panels_in_place(_three_plots):
    # Arrange
    live, again = _three_plots
    # Act
    places = [
        [v for ax in fig.get_axes() for v in ax.get_position().bounds]
        for fig in (live, again)
    ]
    # Assert
    assert places[1] == pytest.approx(places[0])


NAMES = {
    "plain": ("temperature_C", "hardness_GPa"),
    "long": ("Sintering temperature in the second furnace (°C)", "Vickers hardness HV10 (GPa)"),
    "japanese": ("焼結温度（℃）", "ビッカース硬さ（GPa）"),
}


def _first_figure(tmp_path, names):
    """What a new person does: a new figure, a table, Plot."""
    from types import SimpleNamespace

    from figrecipe._django.handlers._files_new import handle_api_new
    from figrecipe._django.handlers.datatable import (
        handle_datatable_import,
        handle_datatable_plot,
    )
    from figrecipe._django.services import _editor_cache

    def ask(body):
        return SimpleNamespace(
            body=json.dumps(body).encode(), GET={"working_dir": str(tmp_path)}, META={}
        )

    made = json.loads(handle_api_new(ask({}), None).content)
    recipe = tmp_path / made["file"]
    editor = next(e for e, _ in _editor_cache.values() if e.recipe_path == recipe)
    rows = "\n".join(f"{1300 + 25 * i},{10 + i % 4}" for i in range(10))
    handle_datatable_import(ask({"content": ",".join(names) + "\n" + rows, "format": "csv"}), editor)
    handle_datatable_plot(ask({"plot_type": "line", "x": names[0], "columns": [names[1]]}), editor)
    return editor


@pytest.mark.parametrize("names", NAMES.values(), ids=NAMES)
@pytest.mark.parametrize("opened", ["live", "again"])
def test_both_axis_names_are_on_the_page(_django_ready, tmp_path, names, opened):
    # Arrange
    editor = _first_figure(tmp_path, names)
    fig = editor.fig if opened == "live" else fr.reproduce(editor.recipe_path)[0]
    # Act
    fig.fig.canvas.draw()
    page = fig.fig.bbox
    boxes = [a.label.get_window_extent() for a in (fig.fig.axes[0].xaxis, fig.fig.axes[0].yaxis)]
    # Assert
    assert [
        box.x0 >= 0 and box.y0 >= 0 and box.x1 <= page.x1 and box.y1 <= page.y1 for box in boxes
    ] == [True, True]


def test_room_for_the_names_leaves_the_size_of_the_axes(_django_ready, tmp_path):
    # Arrange
    from figrecipe._editor._label_room import keep_names_on_page

    fig, ax = fr.subplots(
        axes_width_mm=40, axes_height_mm=30, margin_bottom_mm=1, constrained_layout=False
    )
    ax.set_xlabel("temperature", fontsize=90)
    before = ax.get_window_extent().size / fig.fig.dpi
    # Act
    grown = keep_names_on_page(fig)
    after = ax.get_window_extent().size / fig.fig.dpi
    # Assert
    assert (grown, after.tolist()) == (True, pytest.approx(before.tolist()))


def test_a_new_figure_has_no_title(_django_ready, tmp_path):
    # Arrange
    # Act
    editor = _first_figure(tmp_path, NAMES["plain"])
    # Assert
    assert editor.fig.flat[0].get_title() == ""


def test_the_saved_picture_has_a_white_page(_django_ready, tmp_path):
    # Arrange
    from PIL import Image

    # Act
    editor = _first_figure(tmp_path, NAMES["plain"])
    # Assert
    with Image.open(editor.recipe_path.with_suffix(".png")) as picture:
        assert (picture.mode, picture.getpixel((0, 0))) == ("RGB", (255, 255, 255))


def test_save_writes_the_one_picture_of_the_figure(_django_ready, tmp_path):
    # Arrange
    from figrecipe._django.handlers.style import handle_save

    editor = _first_figure(tmp_path, NAMES["plain"])
    # Act
    handle_save(_PostRequest({"overrides": {}}), editor)
    # Assert
    assert [p.name for p in tmp_path.rglob("*.png")] == ["new_figure_001.png"]


def test_reset_look_gives_back_the_figure_of_the_recipe(_django_ready, tmp_path):
    # Arrange
    from figrecipe._django.handlers.style import handle_restore

    editor = _first_figure(tmp_path, NAMES["plain"])
    before = editor.fig.flat[0].xaxis.label.get_fontsize()
    editor.style_overrides.update_manual_overrides({"fonts_axis_label_pt": before + 9})
    # Act
    answer = handle_restore(_PostRequest({}), editor)
    # Assert
    assert (answer.status_code, editor.fig.flat[0].xaxis.label.get_fontsize()) == (200, before)


def test_saving_an_old_figure_repairs_its_recipe_too(_django_ready, tmp_path):
    # Arrange
    from figrecipe._django.handlers.style import handle_save
    from figrecipe._django.services import _create_editor

    fig, ax = fr.subplots(constrained_layout=False)
    ax.plot([100, 200], [100, 200])
    ax.set_xlabel("temperature", fontsize=40)
    ax.set_ylabel("hardness", fontsize=40)
    recipe = tmp_path / "old.yaml"
    fig.save_recipe(recipe)
    before = fr.reproduce(recipe)[0].fig.get_size_inches().tolist()
    # Act
    handle_save(_PostRequest({"overrides": {}}), _create_editor(str(recipe), None))
    again = fr.reproduce(recipe)[0].fig
    again.canvas.draw()
    boxes = [a.label.get_window_extent() for a in (again.axes[0].xaxis, again.axes[0].yaxis)]
    grown = [bool(now > was) for now, was in zip(again.get_size_inches(), before)]
    # Assert
    assert (grown, [bool(box.x0 >= 0 and box.y0 >= 0) for box in boxes]) == ([True, True], [True, True])


def test_saving_a_figure_with_room_leaves_its_recipe_alone(_django_ready, tmp_path):
    # Arrange
    from figrecipe._django.handlers.style import handle_save

    editor = _first_figure(tmp_path, NAMES["plain"])
    before = editor.recipe_path.read_bytes()
    # Act
    handle_save(_PostRequest({"overrides": {}}), editor)
    # Assert
    assert editor.recipe_path.read_bytes() == before
