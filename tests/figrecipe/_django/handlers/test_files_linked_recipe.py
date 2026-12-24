"""A recipe linked under a stable name is listed once and opens with its data.

A project pipeline may save a figure inside its run-output folder and link a
stable name to it (``figures/sample_plot.yaml`` -> ``../scripts/run_out/
figures/sample_plot.yaml``). The editor must offer that figure once, open it
through the link, and never return a server path when something is missing.
"""

import os

from figrecipe._host._project_files import project_files
from tests.integration.test_project_capability import (  # noqa: F401 - fixture registration
    ProjectProvider,
    hosted,
    post,
)


def _linked_recipe(project):
    import figrecipe as fr

    out = project / "scripts" / "run_out" / "figures"
    out.mkdir(parents=True)
    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="line")
    with project_files(project):
        fr.save(  # stx-allow: STX-FM019
            fig, out / "sample_plot.png", validate=False, verbose=False
        )
    figures = project / "figures"
    figures.mkdir()
    (figures / "sample_plot.yaml").symlink_to(
        os.path.relpath(out / "sample_plot.yaml", figures)
    )
    return out


def test_linked_recipe_is_listed_once_under_its_stable_name(hosted):
    # Arrange
    client, root = hosted
    _linked_recipe(root / "alpha")
    # Act
    response = client.get("/apps/figrecipe/api/files?project=alpha")
    # Assert
    assert [f["path"] for f in response.json()["files"]] == ["figures/sample_plot.yaml"]


def test_linked_recipe_opens_with_its_data(hosted):
    # Arrange
    client, root = hosted
    _linked_recipe(root / "alpha")
    # Act
    response = post(
        client, "api/switch?project=alpha", {"path": "figures/sample_plot.yaml"}
    )
    # Assert
    assert (response.status_code, bool(response.json().get("image"))) == (200, True)


def test_missing_data_error_carries_no_server_path(hosted):
    # Arrange
    client, root = hosted
    out = _linked_recipe(root / "alpha")
    for csv in (out / "sample_plot_data").glob("*.csv"):
        csv.unlink()
    # Act
    response = post(
        client, "api/switch?project=alpha", {"path": "figures/sample_plot.yaml"}
    )
    # Assert
    assert str(root) not in response.content.decode()


def test_missing_data_error_names_the_project_relative_file(hosted):
    # Arrange
    client, root = hosted
    out = _linked_recipe(root / "alpha")
    for csv in (out / "sample_plot_data").glob("*.csv"):
        csv.unlink()
    # Act
    response = post(
        client, "api/switch?project=alpha", {"path": "figures/sample_plot.yaml"}
    )
    # Assert
    assert (
        "scripts/run_out/figures/sample_plot_data/line_x.csv"
        in (response.json()["error"])
    )
