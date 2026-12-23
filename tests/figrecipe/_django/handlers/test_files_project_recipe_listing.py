"""A hosted project's existing recipes are listed for the editor to open.

A Hub project created from a template ships `figures/<name>.yaml` next to its
rendered `.png`. The editor's empty states offer what `api/files` lists, so
the listing must find a saved recipe in a project subdirectory through the
project capability, and `api/switch` must open it by that same path.
"""

from tests.figrecipe._django.handlers.test__files_tree import _saved_recipe_text
from tests.integration.test_project_capability import (  # noqa: F401 - fixture registration
    ProjectProvider,
    hosted,
    post,
)


def test_saved_recipe_in_figures_dir_is_listed_for_the_selected_project(hosted):
    # Arrange
    client, root = hosted
    figures = root / "alpha" / "figures"
    figures.mkdir()
    (figures / "sample_plot.yaml").write_text(_saved_recipe_text())
    (figures / "sample_plot.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (root / "beta" / "other.yaml").write_text(_saved_recipe_text())
    # Act
    response = client.get("/apps/figrecipe/api/files?project=alpha")
    # Assert
    assert (
        response.status_code,
        [(f["path"], f["has_image"]) for f in response.json()["files"]],
    ) == (200, [("figures/sample_plot.yaml", True)])


def test_listed_recipe_path_opens_through_api_switch(hosted):
    # Arrange -- a real, renderable recipe saved by figrecipe itself.
    import figrecipe as fr
    from figrecipe._host._project_files import project_files

    client, root = hosted
    figures = root / "alpha" / "figures"
    figures.mkdir()
    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="line")
    with project_files(root / "alpha"):
        fr.save(  # stx-allow: STX-FM019
            fig, figures / "sample_plot.png", validate=False, verbose=False
        )
    files = client.get("/apps/figrecipe/api/files?project=alpha").json()["files"]
    path = files[0]["path"]
    # Act
    response = post(client, "api/switch?project=alpha", {"path": path})
    # Assert
    opened = response.status_code == 200 and bool(response.json().get("image"))
    assert (path, opened) == ("figures/sample_plot.yaml", True), response.content[:300]
