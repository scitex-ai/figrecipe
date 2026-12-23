"""The hosted editor reads and writes a figure's files in its own project only."""

import json
import os

import pytest
from ruamel.yaml import YAML

from figrecipe._host._project_files import project_files
from tests.integration.test_project_capability import (  # noqa: F401 - fixture registration
    hosted,
    post,
)

URL = "/apps/figrecipe/"


def _figure(folder, name="plot"):
    import figrecipe as fr

    fig, ax = fr.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], id="line")
    with project_files(folder):
        fr.save(  # stx-allow: STX-FM019
            fig, folder / f"{name}.png", validate=False, verbose=False
        )
    return folder / f"{name}.yaml"


def _color(client, color="red"):
    body = {"call_id": "line", "param": "color", "value": color}
    return post(client, "update_call?project=alpha&recipe=plot.yaml", body)


def test_an_edit_refreshes_the_image_beside_the_recipe(hosted):
    # Arrange
    client, root = hosted
    recipe = _figure(root / "alpha")
    before = recipe.with_suffix(".png").read_bytes()
    # Act
    saved = _color(client).json()["saved"]
    # Assert
    assert (saved, recipe.with_suffix(".png").read_bytes() != before) == (True, True)


@pytest.mark.parametrize("name", ["plot.png", "plot.tex"])
def test_an_edit_does_not_write_through_a_link(hosted, name):
    # Arrange
    client, root = hosted
    _figure(root / "alpha")
    (root / "alpha" / name).unlink(missing_ok=True)
    (root / "alpha" / name).symlink_to(root / "beta" / "data.txt")
    # Act
    _color(client)
    # Assert
    assert (root / "beta" / "data.txt").read_text() == "beta"


def test_an_edit_that_was_not_saved_says_so(hosted):
    # Arrange
    client, root = hosted
    _figure(root / "alpha")
    (root / "alpha" / "plot.png").unlink()
    (root / "alpha" / "plot.png").symlink_to("data.txt")
    # Act
    answer = _color(client).json()
    # Assert
    assert answer["saved"] is False


def test_a_folder_that_became_a_link_receives_nothing(hosted):
    # Arrange
    client, root = hosted
    folder = root / "alpha" / "sub"
    folder.mkdir()
    _figure(folder)
    url = "update_call?project=alpha&recipe=sub/plot.yaml"
    body = {"call_id": "line", "param": "color", "value": "red"}
    post(client, url, body)  # the editor now knows this recipe
    folder.rename(root / "alpha" / "moved")
    folder.symlink_to(root / "beta", target_is_directory=True)
    # Act
    post(client, url, body)
    # Assert
    assert sorted(p.name for p in (root / "beta").iterdir()) == ["data.txt"]


def test_an_edited_link_in_the_data_folder_leaves_its_target(hosted):
    # Arrange
    from figrecipe._utils._numpy_io import save_array_csv

    _, root = hosted
    source = root / "alpha" / "source.csv"
    source.write_text("1\n")
    (root / "alpha" / "linked.csv").symlink_to(source)
    import numpy as np

    # Act
    with project_files(root / "alpha"):
        save_array_csv(np.array([2.0]), root / "alpha" / "linked.csv")
    # Assert
    assert source.read_text() == "1\n"


def test_a_linked_recipe_is_edited_where_it_is(hosted):
    # Arrange
    client, root = hosted
    out = root / "alpha" / "run_out"
    out.mkdir()
    _figure(out)
    link = root / "alpha" / "plot.yaml"
    link.symlink_to(os.path.join("run_out", "plot.yaml"))
    # Act
    _color(client)
    # Assert
    assert (link.is_symlink(), "red" in (out / "plot.yaml").read_text()) == (True, True)


def _table(root, csv_path):
    """A recipe with its data in one table, named by ``csv_path``."""
    recipe = _figure(root / "alpha")
    yaml = YAML()
    data = yaml.load(recipe.read_text())
    data["data"] = {"csv_format": "single", "csv_path": csv_path}
    with recipe.open("w") as stream:
        yaml.dump(data, stream)
    return "id,r0c0_line_x,r0c0_line_y\n0,1,7\n1,2,8\n"


def test_a_data_table_is_the_one_the_recipe_names(hosted):
    # Arrange
    client, root = hosted
    table = _table(root, "sub/table.csv")
    (root / "alpha" / "sub").mkdir()
    (root / "alpha" / "sub" / "table.csv").write_text(table)
    # The same name one level deeper leads out of the project.
    (root / "beta" / "table.csv").write_text(table.replace("7", "99"))
    (root / "alpha" / "sub" / "sub").symlink_to(root / "beta")
    # Act
    answer = client.get(f"{URL}calls?project=alpha&recipe=plot.yaml")
    # Assert
    assert ("[7, 8]" in answer.content.decode(), "99" in answer.content.decode()) == (
        True,
        False,
    )


def _diagram(root, source):
    from figrecipe._diagram._diagram._core import Diagram

    diagram = Diagram(width_mm=40, height_mm=40)
    diagram.add_icon("i", str(source), x_mm=20, y_mm=20, width_mm=10, height_mm=10)
    (root / "alpha" / "d.yaml").write_text(
        json.dumps({"type": "diagram", "diagram": diagram.to_dict()})
    )


def _picture(path):
    from PIL import Image

    Image.new("RGB", (8, 8), "red").save(path)  # stx-allow: STX-FM019
    return path


def test_an_icon_of_another_project_is_not_drawn(hosted):
    # Arrange
    client, root = hosted
    _diagram(root, _picture(root / "beta" / "icon.png"))
    # Act
    answer = post(client, "api/switch?project=alpha", {"path": "d.yaml"})
    # Assert
    assert (answer.status_code, "icon.png" in answer.json()["error"]) == (400, True)


def test_an_icon_of_this_project_is_drawn(hosted):
    # Arrange
    client, root = hosted
    _picture(root / "alpha" / "icon.png")
    _diagram(root, "icon.png")
    # Act
    answer = post(client, "api/switch?project=alpha", {"path": "d.yaml"})
    # Assert
    assert answer.status_code == 200


def test_live_only_keys_in_a_recipe_are_dropped(tmp_path):
    # Arrange
    from figrecipe._serializer import load_recipe

    recipe = _figure(tmp_path)
    yaml = YAML()
    data = yaml.load(recipe.read_text())
    call = next(iter(data["axes"].values()))["calls"][0]
    call["args"] = [{"name": "x", "data": [1, 2], "_source_file": "/etc/hostname"}]
    with recipe.open("w") as stream:
        yaml.dump(data, stream)
    # Act
    record = load_recipe(recipe)
    # Assert
    assert "_source_file" not in next(iter(record.axes.values())).calls[0].args[0]


# EOF
