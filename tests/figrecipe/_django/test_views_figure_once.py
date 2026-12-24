"""One recipe file is one panel of a figure, however it is named or opened.

Shipped page in a real browser, synthetic HTTP (see the chooser fixture). The
server answers with the full path of a recipe, while the file tree and the
gallery name it relative to the working directory.
"""

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "chooser_keyboard_fixture", Path(__file__).with_name("_chooser_keyboard_fixture.py")
)
_ADAPTER = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_ADAPTER)
browser = _ADAPTER.browser
editor_server = _ADAPTER.editor_server
chooser = _ADAPTER.chooser
_settle = _ADAPTER._MOBILE._settle

pytestmark = pytest.mark.parametrize("view", [(False, "en")], ids=["desktop-en"])

FIRST = "synthetic.yaml"  # what the page of the fixture opens with
NAME = "plot_specgram.yaml"
FULL = "/synthetic/" + NAME


def _tree(route):
    tree = [
        {"name": name, "path": name, "type": "file", "has_image": True}
        for name in (FIRST, NAME, "other.yaml")
    ]
    route.fulfill(json={"success": True, "tree": tree, "working_dir": "/synthetic"})


@pytest.fixture
def page(chooser):
    """The editor with its file tree in view, which the plain fixture hides."""
    page = chooser.page
    page.route("**/api/tree**", _tree)
    page.reload(wait_until="networkidle")
    page.locator(".placed-figure").first.wait_for()
    page.evaluate(
        "document.getElementById('ws-worktree-tree').style.cssText ="
        "'position:fixed;left:0;bottom:0;width:260px;height:300px;z-index:9999'"
    )
    return page


def _toast(page, word):
    """Wait for the editor's answer, then for what it loads after it."""
    page.locator("[class*=toast]", has_text=word).first.wait_for()
    page.wait_for_load_state("networkidle")
    _settle(page)


def _add_template(page):
    page.locator(".inner-editor__tabs").get_by_role(
        "tab", name="Panels", exact=True
    ).click()
    page.locator(".editor-panel-page .plot-type-nav").get_by_role(
        "button", name="Special", exact=True
    ).click()
    page.locator(".gallery-panel .gallery-item", has_text="Spectrogram").click()


def _open_in_tree(page, name):
    page.locator("#ws-worktree-tree").get_by_text(name, exact=True).dblclick()


def _open_from_host(page, path):
    """The page around the editor names the file to open."""
    page.evaluate(
        "path => postMessage({type: 'figrecipe:switchFile', path}, '*')", path
    )


def _panels(page):
    """The file of every panel of every figure, and whether it is the chosen one."""
    return page.locator(
        ".inner-editor__tabrow:nth-child(2) .inner-editor__tabitem"
    ).evaluate_all("tabs => tabs.map(t => [t.title, t.ariaCurrent === 'true'])")


def test_template_added_twice_is_one_panel(page):
    # Arrange
    _add_template(page)
    _toast(page, "Added")
    # Act
    _add_template(page)
    _toast(page, "Already on canvas")
    # Assert
    assert _panels(page) == [[FIRST, False], [FULL, True]]


def test_file_opened_twice_in_the_tree_is_one_panel(page):
    # Arrange
    _open_in_tree(page, NAME)
    _toast(page, "Added")
    # Act
    _open_in_tree(page, NAME)
    _toast(page, "Already on canvas")
    # Assert
    assert _panels(page) == [[FIRST, False], [FULL, True]]


@pytest.mark.parametrize(
    "names", [(NAME, FULL), (FULL, NAME)], ids=["rel-abs", "abs-rel"]
)
def test_file_named_in_both_ways_is_one_panel(page, names):
    # Arrange
    _open_from_host(page, names[0])
    _toast(page, "Added")
    # Act
    _open_from_host(page, names[1])
    _toast(page, "Already on canvas")
    # Assert
    assert _panels(page) == [[FIRST, False], [FULL, True]]


def test_first_figure_opened_by_its_full_path_is_selected(page):
    # Arrange
    _open_in_tree(page, NAME)
    _toast(page, "Added")
    # Act
    _open_from_host(page, "/synthetic/" + FIRST)
    _toast(page, "Already on canvas")
    # Assert
    assert _panels(page) == [[FIRST, True], [FULL, False]]


def test_file_behind_a_link_opened_twice_is_one_panel(page, editor_server):
    # Arrange
    real = "/elsewhere/" + NAME
    preview = page.request.get(editor_server[0] + "/preview").json()
    answer = dict(preview, working_dir="/synthetic", recipe_path=real)
    page.route("**/api/switch**", lambda route: route.fulfill(json=answer))
    _open_in_tree(page, NAME)
    _toast(page, "Added")
    # Act
    _open_in_tree(page, NAME)
    _toast(page, "Already on canvas")
    # Assert
    assert _panels(page) == [[FIRST, False], [real, True]]


def test_figure_can_be_added_as_a_panel_of_another_figure(page):
    # Arrange
    _open_in_tree(page, NAME)
    _toast(page, "Added")
    _open_in_tree(page, "other.yaml")
    _toast(page, "Added: other.yaml")
    # Act
    _add_template(page)
    _toast(page, "Added: " + NAME)
    # Assert
    assert _panels(page) == [
        [FIRST, False],
        [FULL, False],
        ["/synthetic/other.yaml", False],
        [FULL, True],
    ]
