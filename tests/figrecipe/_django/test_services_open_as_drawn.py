"""A figure opened in the editor stands as it was made, whatever style this process has loaded.

A SERI chart (its labels need more room than the style's 1 mm margins) opened with
its title, its answers and its axis label outside the picture, 2026-12-24.
"""

import os

import matplotlib.pyplot as plt
import pytest

import figrecipe as fr

django = pytest.importorskip("django")

ANSWERS = ["Supermarket", "Convenience store", "Drugstore", "Online"]


@pytest.fixture(scope="module", autouse=True)
def django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import override_settings

    with override_settings(ALLOWED_HOSTS=["*"]):
        yield


@pytest.fixture
def recipe(tmp_path):
    """Made with room for its labels; afterwards a style is left behind in this process."""
    from figrecipe._django.services import _editor_cache
    from figrecipe.styles import load_style, unload_style

    load_style("SCITEX")
    fig, ax = fr.subplots(axes_width_mm=80, axes_height_mm=28)
    fig._fig.set_size_inches(4.49, 2.17)
    fig._fig.subplots_adjust(left=0.3, right=0.91, bottom=0.27, top=0.78)
    ax.barh(ANSWERS, [5, 3, 1, 2], id="answers")
    ax.set_title("Where do you shop?", loc="left")
    ax.set_xlabel("Answers")
    fr.save(
        fig, tmp_path / "chart.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    yield tmp_path / "chart.yaml"
    _editor_cache.clear()
    unload_style()
    plt.close("all")


def preview(recipe):
    from django.test import Client

    return Client().get("/preview", {"dpi": 96, "recipe": recipe}).json()


def update(recipe, **overrides):
    import json

    from django.test import Client

    return (
        Client()
        .post(
            f"/update?recipe={recipe}",
            json.dumps({"overrides": overrides}),
            content_type="application/json",
        )
        .json()
    )


def test_an_untouched_chart_has_its_axes_where_its_recipe_has_them(recipe):
    # Arrange
    drawn, _ = fr.reproduce(recipe)
    drawn._fig.canvas.draw()
    wanted = drawn._fig.axes[0].get_position().bounds
    # Act
    answer = preview(recipe)
    # Assert
    box, size = answer["bboxes"]["ax0_axes"], answer["img_size"]
    assert [box["x"] / size["width"], box["width"] / size["width"]] == pytest.approx(
        [wanted[0], wanted[2]], abs=0.01
    )


def test_the_labels_of_an_untouched_chart_lie_inside_the_picture(recipe):
    # Arrange
    names = ("ax0_yticks", "ax0_xlabel")
    # Act
    answer = preview(recipe)
    # Assert
    boxes, size = [answer["bboxes"][name] for name in names], answer["img_size"]
    assert all(
        box["x"] >= 0 and box["y"] + box["height"] <= size["height"] for box in boxes
    )


def test_a_margin_the_user_sets_moves_the_axes(recipe):
    # Arrange
    before = preview(recipe)["bboxes"]["ax0_axes"]["x"]
    # Act
    after = update(recipe, margins_left_mm=50)["bboxes"]["ax0_axes"]["x"]
    # Assert
    assert after > before + 20


def test_a_style_loaded_by_somebody_else_changes_nothing_in_the_picture(recipe):
    # Arrange
    from figrecipe._django.services import _editor_cache
    from figrecipe.styles import unload_style

    with_a_style = preview(recipe)["image"]
    # Act
    unload_style()
    _editor_cache.clear()
    # Assert
    assert preview(recipe)["image"] == with_a_style


def test_a_theme_chosen_in_the_editor_leaves_the_axes_where_they_are(recipe):
    # Arrange
    from figrecipe._django.services import _create_editor

    editor = _create_editor(str(recipe))
    # Act
    editor.overrides.programmatic_style.update(margins_left_mm=1, fonts_title_pt=8)
    # Assert
    assert editor.get_effective_style()["layout_set_by_user"] == {}
