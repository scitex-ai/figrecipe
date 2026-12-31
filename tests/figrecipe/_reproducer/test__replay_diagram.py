"""Smoke import mirror for figrecipe._reproducer._replay_diagram.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__reproducer__replay_diagram_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._reproducer._replay_diagram"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.fixture
def styled_diagram_recipe(tmp_path):
    import figrecipe as fr
    from figrecipe.diagram import Diagram

    diagram = Diagram(title="System", width_mm=120, height_mm=60)
    diagram.add_box("a", "Workstation", x_mm=25, y_mm=27, width_mm=32, height_mm=18)
    diagram.add_box("b", "Cluster", x_mm=90, y_mm=27, width_mm=32, height_mm=18)
    diagram.add_arrow("a", "b", label="SSH", label_offset_mm=(0, 4))
    fr.load_style("SCITEX")
    try:
        diagram.save(tmp_path / "original.pdf", save_debug=False)
    finally:
        fr.unload_style()

    return tmp_path / "original.yaml"


def test_standalone_diagram_replay_preserves_style_font_sizes(styled_diagram_recipe):
    # Arrange
    import figrecipe as fr

    output = styled_diagram_recipe.with_name("resaved.pdf")
    figure, _ = fr.reproduce(styled_diagram_recipe)
    # Act
    figure.savefig(output)
    replayed, _ = fr.reproduce(output.with_suffix(".yaml"))
    font_sizes = {t.get_text(): t.get_fontsize() for t in replayed.fig.axes[0].texts}
    # Assert
    assert font_sizes == {"System": 8, "Workstation": 7, "Cluster": 7, "SSH": 6}


def test_standalone_diagram_replay_without_font_snapshot_uses_fallback(
    styled_diagram_recipe,
):
    # Arrange
    import yaml

    import figrecipe as fr

    legacy = yaml.safe_load(styled_diagram_recipe.read_text())
    legacy.pop("font_config")
    legacy.pop("rcparams")
    source = styled_diagram_recipe.with_name("legacy.yaml")
    source.write_text(yaml.safe_dump(legacy))
    # Act
    figure, _ = fr.reproduce(source)
    font_sizes = {t.get_text(): t.get_fontsize() for t in figure.fig.axes[0].texts}
    # Assert
    assert font_sizes == {"System": 11, "Workstation": 9, "Cluster": 9, "SSH": 7}
