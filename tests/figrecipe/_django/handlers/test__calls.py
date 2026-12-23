"""The Details panel: the calls of a panel, and editing one of them.

``test_the_page_is_tested_with_the_answers_of_this_server`` keeps the file the
page's own test reads (``frontend/tests/answers/details-panel.json``) equal to
what the server really sends.
"""

import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_hex

import figrecipe as fr

django = pytest.importorskip("django")

ANSWERS = (
    Path(__file__).resolve().parents[4]
    / "src/figrecipe/_django/frontend/tests/answers/details-panel.json"
)


def make_recipe(folder):
    """Two panels; the second has a reference line drawn before its plots."""
    fig, axes = fr.subplots(1, 2)
    axes[0].bar([1, 2, 3], [2, 5, 3], id="bars")
    axes[0].set_title("Counts")
    axes[1].axhline(1.0)
    axes[1].plot([0, 1, 2], [0, 1, 4], id="first")
    axes[1].plot(
        [0, 1, 2],
        [1, 2, 2],
        id="second",
        color="red",
        linewidth=2,
        marker="o",
        label="B",
    )
    axes[1].set_title("Rates")
    axes[1].legend(loc="upper left")
    fr.save(
        fig, folder / "p.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    plt.close(fig._fig)
    return folder / "p.yaml"


class Page:
    """The requests the page sends for one open figure."""

    def __init__(self, recipe):
        from django.test import Client

        self.client, self.recipe = Client(), recipe
        self.color_map = self.get("hitmap")["color_map"]

    def get(self, endpoint, **query):
        answer = self.client.get(f"/{endpoint}", {**query, "recipe": self.recipe})
        assert answer.status_code == 200, answer.content[:300]
        return answer.json()

    def post(self, endpoint, **body):
        return self.client.post(
            f"/{endpoint}?recipe={self.recipe}",
            json.dumps(body),
            content_type="application/json",
        )


@pytest.fixture(scope="module", autouse=True)
def django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import override_settings

    with override_settings(ALLOWED_HOSTS=["*"]):
        yield


@pytest.fixture
def page(tmp_path):
    yield Page(make_recipe(tmp_path))
    plt.close("all")


def lines_in_the_recipe(recipe, panel=1):
    figure, _ = fr.reproduce(recipe)
    found = {
        line.get_label(): (
            to_hex(line.get_color()),
            line.get_linewidth(),
            line.get_marker(),
        )
        for line in figure.get_axes()[panel].lines
    }
    plt.close(figure._fig)
    return found


def answers(page):
    """What the page asks for when a line of the second panel is selected."""
    shown = ("type", "call_id", "original_color")
    return {
        "calls": page.get("calls", ax_index=1),
        "color_map": {
            key: {name: entry[name] for name in shown if name in entry}
            for key, entry in page.color_map.items()
            if key.startswith("ax1_line")
        },
        "labels": page.get("get_labels", ax_index=1),
        "legend": page.get("get_legend_info", ax_index=1),
    }


def test_the_page_is_tested_with_the_answers_of_this_server(page):
    # Arrange
    kept = json.loads(ANSWERS.read_text())
    # Act
    sent = answers(page)
    # Assert
    assert sent == kept


def test_a_reference_line_has_no_recorded_call(page):
    # Arrange
    keys = ["ax1_line0", "ax1_line1", "ax1_line2"]
    # Act
    names = sorted((page.color_map[key]["call_id"] or "") for key in keys)
    # Assert
    assert names == ["", "first", "second"]


def test_a_colour_reaches_the_chosen_line_only(page):
    # Arrange
    before = lines_in_the_recipe(page.recipe)
    # Act
    answer = page.post("update_call", call_id="second", param="color", value="#cc3399")
    # Assert
    after = lines_in_the_recipe(page.recipe)
    assert (answer.json()["saved"], after["B"][0], {**after, "B": 0}) == (
        True,
        "#cc3399",
        {**before, "B": 0},
    )


@pytest.mark.parametrize(
    "param, value, shown",
    [
        ("color", "#cc3399", ("#cc3399", 2.0, "o")),
        ("linewidth", 5, ("#ff4632", 5.0, "o")),
        ("marker", "s", ("#ff4632", 2.0, "s")),
    ],
)
def test_the_canvas_shows_what_the_recipe_holds(page, param, value, shown):
    from figrecipe._django.services import _editor_cache

    # Arrange
    page.post("update_call", call_id="second", param=param, value=value)
    # Act
    figure = max(_editor_cache.values(), key=lambda kept: kept[1])[0].fig
    line = next(x for x in figure.get_axes()[1].lines if x.get_label() == "B")
    canvas = (to_hex(line.get_color()), line.get_linewidth(), line.get_marker())
    # Assert
    assert (canvas, lines_in_the_recipe(page.recipe)["B"]) == (shown, shown)


def test_a_line_can_be_clicked_again_after_an_edit(page):
    import base64
    import io

    import numpy as np
    from PIL import Image

    # Arrange
    page.get("preview", dpi=96, dark_mode="false")
    page.post("update_call", call_id="first", param="color", value="#cc3399")
    # Act
    hitmap = page.get("hitmap")
    pixels = np.asarray(
        Image.open(io.BytesIO(base64.b64decode(hitmap["image"]))).convert("RGB")
    )
    rgb = hitmap["color_map"]["ax1_line1"]["rgb"]
    # Assert
    assert (pixels == rgb).all(axis=2).sum() > 100


def test_a_new_name_shows_in_the_drawn_legend(page):
    from figrecipe._django.services import _editor_cache

    # Arrange
    page.post("update_call", call_id="second", param="label", value="Control")
    # Act
    figure = max(_editor_cache.values(), key=lambda kept: kept[1])[0].fig
    texts = [t.get_text() for t in figure.get_axes()[1].get_legend().get_texts()]
    # Assert
    assert texts == ["Control"]


def test_a_value_matplotlib_refuses_leaves_the_figure_as_it_was(page):
    # Arrange
    before = page.get("calls", ax_index=1)
    # Act
    answer = page.post("update_call", call_id="second", param="marker", value="zz")
    # Assert
    after = page.get("calls", ax_index=1)
    assert (answer.status_code, after, page.get("preview")["image"] != "") == (
        400,
        before,
        True,
    )


@pytest.mark.parametrize("param", ["transform", "figure", "no_such_setting"])
def test_a_setting_that_cannot_be_changed_is_refused_and_not_saved(page, param):
    # Arrange
    before = page.recipe.read_bytes()
    # Act
    answer = page.post("update_call", call_id="second", param=param, value="x")
    # Assert
    assert (answer.status_code, param in answer.json()["error"]) == (400, True) and (
        page.recipe.read_bytes() == before
    )


def test_panels_that_repeat_an_id_are_edited_one_by_one(tmp_path):
    # Arrange
    fig, axes = fr.subplots(1, 2)
    for ax in axes:
        ax.plot([0, 1], [0, 1], id="same", label="L", color="#112233")
    fr.save(
        fig, tmp_path / "p.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    page = Page(tmp_path / "p.yaml")
    name = page.get("calls", ax_index=1)["calls"][0]["call_id"]
    # Act
    page.post("update_call", call_id=name, param="color", value="#cc3399")
    # Assert
    colours = [lines_in_the_recipe(page.recipe, n)["L"][0] for n in (0, 1)]
    assert colours == ["#112233", "#cc3399"]


def test_bars_of_two_calls_are_edited_apart(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.bar([0, 1, 2, 3], [1, 2, 3, 4], id="four", color="#112233")
    ax.bar([5], [2], id="one", color="#445566")
    fr.save(
        fig, tmp_path / "p.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    page = Page(tmp_path / "p.yaml")
    # Act
    page.post(
        "update_call",
        call_id=page.color_map["ax0_bar4"]["call_id"],
        param="color",
        value="#cc3399",
    )
    # Assert
    figure, ax = fr.reproduce(tmp_path / "p.yaml")
    assert [to_hex(p.get_facecolor()) for p in ax.patches] == ["#112233"] * 4 + [
        "#cc3399"
    ]


# EOF
