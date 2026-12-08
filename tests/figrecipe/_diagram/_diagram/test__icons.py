"""Smoke import mirror for figrecipe._diagram._diagram._icons.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import uuid

import pytest


def test_import__diagram__diagram__icons_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._diagram._diagram._icons"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def replayed(tmp_path):
    """Render a pack icon, replay it from its recipe, and save the replay."""
    from figrecipe._serializer._clew import collecting_inputs
    from figrecipe.diagram import Diagram, register_icon_pack

    root = tmp_path
    pack = f"test-vector@{uuid.uuid4().hex[:8]}"
    asset = root / "key.svg"
    asset.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
        '<path d="M0 0H16V16H0Z"/></svg>'
    )
    register_icon_pack(pack, root)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("key", f"{pack}:key", 25, 15)
    diagram.render()
    restored = Diagram.from_dict(diagram.to_dict())
    with collecting_inputs() as paths:
        output = restored.save(root / "icon.svg", save_debug=False, copy_icons=False)
    return {
        "asset": asset,
        "paths": paths,
        "output": output,
        "diagram": diagram,
        "restored": restored,
    }


def test_named_icon_reports_its_asset_as_clew_input(replayed):
    # Arrange
    expected = [str(replayed["asset"])]
    # Act
    paths = replayed["paths"]
    # Assert
    assert paths == expected


def test_named_icon_replays_as_vector_svg(replayed):
    # Arrange
    output = replayed["output"]
    # Act
    text = output.read_text()
    # Assert
    assert "<image" not in text


def test_named_icon_recipe_round_trips(replayed):
    # Arrange
    original = replayed["diagram"].to_dict()["icons"]
    # Act
    restored = replayed["restored"].to_dict()["icons"]
    # Assert
    assert restored == original


def test_named_icon_replay_rejects_changed_asset(tmp_path):
    # Arrange
    from PIL import Image

    from figrecipe.diagram import Diagram, register_icon_pack

    asset = tmp_path / "key.png"
    Image.new("RGB", (8, 8), "black").save(asset)
    pack = f"test-resolver@{uuid.uuid4().hex[:8]}"
    register_icon_pack(pack, lambda _name: asset)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("key", f"{pack}:key", 25, 15)
    diagram.render()
    restored = Diagram.from_dict(diagram.to_dict())
    # Act
    Image.new("RGB", (8, 8), "red").save(asset)
    # Assert
    with pytest.raises(ValueError, match="recipe SHA-256"):
        restored.render()


@pytest.mark.parametrize("source", ["warning", "info"])
def test_builtin_icon_glyph_is_at_least_6pt_at_final_size(source):
    # Arrange
    import matplotlib.pyplot as plt

    from figrecipe.diagram import Diagram

    diagram = Diagram(width_mm=40, height_mm=20)
    diagram.add_icon("i", source, 20, 10, width_mm=4, height_mm=4)
    # Act
    fig, ax = diagram.render()
    sizes = [t.get_fontsize() for t in ax.texts if t.get_text().strip()]
    plt.close(fig)
    # Assert
    assert min(sizes) >= 6.0


@pytest.fixture
def figure_with_pack_icon(tmp_path):
    """Save a recorded figure holding a diagram with a licensed pack icon."""
    import figrecipe as fr
    from figrecipe._serializer._clew import collecting_inputs
    from figrecipe.diagram import Diagram, register_icon_pack

    root = tmp_path
    pack = f"test-licensed@{uuid.uuid4().hex[:8]}"
    (root / "solid").mkdir()
    asset = root / "solid" / "server.svg"
    asset.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
        '<path d="M0 0H16V6H0Z M0 10H16V16H0Z"/></svg>'
    )
    register_icon_pack(
        pack,
        root,
        license="CC-BY-4.0",
        attribution="Icons: T (CC BY 4.0).",
    )
    d = Diagram(width_mm=60, height_mm=30)
    d.add_icon("srv", f"{pack}:solid/server", 30, 15, width_mm=10, height_mm=10)
    fig, ax = fr.subplots()
    with collecting_inputs() as paths:
        ax.diagram(d, id="arch")
        _img, yaml_path, _ = fr.save(fig, root / "out" / "fig.png", verbose=False)
    return {"asset": asset, "paths": paths, "yaml": yaml_path, "pack": pack}


def test_figure_save_records_the_icon_file_as_a_clew_input(figure_with_pack_icon):
    # Arrange
    expected = str(figure_with_pack_icon["asset"].resolve())
    # Act
    paths = figure_with_pack_icon["paths"]
    # Assert
    assert expected in paths


def test_figure_recipe_carries_the_icon_pack_licence(figure_with_pack_icon):
    # Arrange
    recipe = figure_with_pack_icon["yaml"]
    # Act
    text = recipe.read_text()
    # Assert
    assert figure_with_pack_icon["pack"] in text and "CC-BY-4.0" in text
