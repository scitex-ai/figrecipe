"""Smoke import mirror for figrecipe._diagram._diagram._icons.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""


import pytest


def test_import__diagram__diagram__icons_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = 'figrecipe._diagram._diagram._icons'
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_named_icon_replays_as_vector_and_reports_clew_input(tmp_path):
    from figrecipe._serializer._clew import collecting_inputs
    from figrecipe.diagram import Diagram, register_icon_pack

    asset = tmp_path / "key.svg"
    asset.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
        '<path d="M0 0H16V16H0Z"/></svg>'
    )
    register_icon_pack("test-vector@1", tmp_path)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("key", "test-vector@1:key", 25, 15)
    diagram.render()
    restored = Diagram.from_dict(diagram.to_dict())

    with collecting_inputs() as paths:
        output = restored.save(tmp_path / "icon.svg", save_debug=False)

    assert paths == [str(asset)]
    assert "<image" not in output.read_text()
    assert restored.to_dict()["icons"] == diagram.to_dict()["icons"]


def test_named_icon_replay_rejects_changed_asset(tmp_path):
    from PIL import Image

    from figrecipe.diagram import Diagram, register_icon_pack

    asset = tmp_path / "key.png"
    Image.new("RGB", (8, 8), "black").save(asset)
    register_icon_pack("test-resolver@1", lambda _name: asset)
    diagram = Diagram(width_mm=50, height_mm=30)
    diagram.add_icon("key", "test-resolver@1:key", 25, 15)
    diagram.render()
    restored = Diagram.from_dict(diagram.to_dict())
    Image.new("RGB", (8, 8), "red").save(asset)

    with pytest.raises(ValueError, match="recipe SHA-256"):
        restored.render()
