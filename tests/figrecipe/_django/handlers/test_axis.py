"""Labels and the legend of the selected panel are read, changed and kept."""

import json
import os

import matplotlib.pyplot as plt
import pytest

import figrecipe as fr

django = pytest.importorskip("django")


@pytest.fixture(scope="module", autouse=True)
def django_ready():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "figrecipe._django.settings")
    django.setup()
    from django.test import override_settings

    with override_settings(ALLOWED_HOSTS=["*"]):
        yield


@pytest.fixture
def recipe(tmp_path):
    fig, axes = fr.subplots(1, 2)
    for ax, name in zip(axes, ("one", "two")):
        ax.plot([0, 1, 2], [0, 1, 4], id=name, label=name)
        ax.set_xlabel(f"X {name}")
        ax.set_ylabel(f"Y {name}")
        ax.set_title(f"Title {name}")
    axes[1].legend(loc="upper left")
    fr.save(
        fig, tmp_path / "p.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    yield tmp_path / "p.yaml"
    plt.close("all")


def get(recipe, endpoint, **query):
    from django.test import Client

    return Client().get(f"/{endpoint}", {**query, "recipe": recipe}).json()


def post(recipe, endpoint, **body):
    from django.test import Client

    return Client().post(
        f"/{endpoint}?recipe={recipe}",
        json.dumps(body),
        content_type="application/json",
    )


@pytest.mark.parametrize("panel, name", [(0, "one"), (1, "two")])
def test_labels_are_those_of_the_selected_panel(recipe, panel, name):
    # Arrange
    wanted = {
        "title": f"Title {name}",
        "xlabel": f"X {name}",
        "ylabel": f"Y {name}",
        "suptitle": "",
    }
    # Act
    labels = get(recipe, "get_labels", ax_index=panel)
    # Assert
    assert labels == wanted


@pytest.mark.parametrize("panel, has", [(0, False), (1, True)])
def test_the_legend_is_that_of_the_selected_panel(recipe, panel, has):
    # Arrange
    # Act
    info = get(recipe, "get_legend_info", ax_index=panel)
    # Assert
    assert info["has_legend"] is has


def test_the_legend_says_where_it_is(recipe):
    # Arrange
    # Act
    info = get(recipe, "get_legend_info", ax_index=1)
    # Assert
    assert info["loc"] == "upper left"


def test_a_dragged_legend_says_its_place_in_the_axes(recipe):
    # Arrange
    post(recipe, "update_legend_position", ax_index=1, loc="custom", x=0.25, y=0.5)
    # Act
    info = get(recipe, "get_legend_info", ax_index=1)
    # Assert
    assert (info["loc"], round(info["x"], 6), round(info["y"], 6)) == (
        "custom",
        0.25,
        0.5,
    )


@pytest.mark.parametrize(
    "label_type, read",
    [("title", "get_title"), ("xlabel", "get_xlabel"), ("ylabel", "get_ylabel")],
)
def test_a_changed_label_is_in_the_recipe(recipe, label_type, read):
    # Arrange
    # Act
    answer = post(
        recipe, "update_label", ax_index=1, label_type=label_type, text="Changed"
    )
    # Assert
    figure, axes = fr.reproduce(recipe)
    texts = [getattr(ax, read)() for ax in axes]
    assert (answer.json()["saved"], texts[0].endswith("one"), texts[1]) == (
        True,
        True,
        "Changed",
    )


@pytest.fixture
def retitled(tmp_path):
    """Two titles, one of its own size, changed in a host without a style."""
    import matplotlib as mpl

    from figrecipe._django.services import _editor_cache

    fig, axes = fr.subplots(1, 2)
    axes[0].set_title("Title one")
    axes[1].set_title("Title two", fontsize=5)
    before = [ax.title.get_fontsize() for ax in axes]
    fr.save(fig, tmp_path / "p.png", validate=False, verbose=False)  # stx-allow: STX-FM019
    recipe = tmp_path / "p.yaml"
    get(recipe, "get_labels")
    with mpl.rc_context(mpl.rcParamsDefault):
        for panel in (0, 1):
            post(recipe, "update_label", ax_index=panel, label_type="title", text="New")
    canvas = max(_editor_cache.values(), key=lambda kept: kept[1])[0].fig
    yield before, canvas, fr.reproduce(recipe)[0]
    plt.close("all")


def test_a_changed_title_keeps_its_size_in_the_recipe(retitled):
    # Arrange
    before, _, reopened = retitled
    # Act
    sizes = [ax.title.get_fontsize() for ax in reopened.get_axes()]
    # Assert
    assert sizes == before


def test_a_changed_title_keeps_its_size_on_the_canvas(retitled):
    # Arrange
    before, canvas, _ = retitled
    # Act
    size = canvas.get_axes()[0].title.get_fontsize()
    # Assert
    assert size == before[0]


@pytest.fixture(params=["left", "right"])
def beside(request, tmp_path):
    """A chart whose title stands at one side."""
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    ax.set_title("At the side", loc=request.param)
    fr.save(fig, tmp_path / "p.png", validate=False, verbose=False)  # stx-allow: STX-FM019
    yield tmp_path / "p.yaml", request.param
    plt.close("all")


def test_a_title_at_the_side_is_in_the_title_field(beside):
    # Arrange
    recipe, _ = beside
    # Act
    labels = get(recipe, "get_labels")
    # Assert
    assert labels["title"] == "At the side"


def test_changing_a_title_at_the_side_leaves_one_title(beside):
    # Arrange
    recipe, side = beside
    post(recipe, "update_label", ax_index=0, label_type="title", text="New")
    # Act
    ax = fr.reproduce(recipe)[0].get_axes()[0]
    # Assert
    assert {p: ax.get_title(loc=p) for p in ("left", "center", "right") if ax.get_title(loc=p)} == {side: "New"}


def test_a_chart_without_a_title_has_an_empty_title_field(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.plot([0, 1], [0, 1], id="line")
    fr.save(fig, tmp_path / "p.png", validate=False, verbose=False)  # stx-allow: STX-FM019
    # Act
    labels = get(tmp_path / "p.yaml", "get_labels")
    # Assert
    assert labels["title"] == ""


def test_a_moved_legend_is_in_the_recipe(recipe):
    # Arrange
    # Act
    answer = post(recipe, "update_legend_position", ax_index=1, loc="lower right")
    # Assert
    figure, axes = fr.reproduce(recipe)
    assert (answer.json()["saved"], axes[1].get_legend()._loc) == (True, 4)


@pytest.mark.parametrize(
    "endpoint, change",
    [
        ("update_legend_position", {"visible": False}),
        ("update_axes_position", {"left": 65, "top": 12, "width": 40, "height": 20}),
    ],
)
def test_a_change_a_recipe_does_not_keep_says_so(recipe, endpoint, change):
    # Arrange
    # Act
    answer = post(recipe, endpoint, ax_index=1, **change).json()
    # Assert
    assert (answer["saved"], answer["kept"]) == (False, False)


# EOF
