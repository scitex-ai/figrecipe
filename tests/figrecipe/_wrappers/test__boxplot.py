"""Smoke import mirror for figrecipe._wrappers._boxplot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest

import figrecipe as fr


def test_import__wrappers__boxplot_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._wrappers._boxplot"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_boxplot_puts_its_labels_under_the_boxes():
    # Arrange
    import figrecipe as fr

    _, ax = fr.subplots()
    # Act
    ax.boxplot([[1, 2, 3], [2, 3, 4]], labels=["A", "B"])
    # Assert
    assert [label.get_text() for label in ax._ax.get_xticklabels()] == ["A", "B"]


@pytest.mark.parametrize("vert", [True, False], ids=["vertical", "horizontal"])
def test_boxplot_leaves_existing_line_appearance_on_save_and_replay(tmp_path, vert):
    # Arrange
    fr.load_style("SCITEX")
    figure, ax = fr.subplots()
    (line,) = ax.plot([0, 2], [4, 4], color="#C45C22", linewidth=2.5)
    output = tmp_path / "box-and-line.png"
    # Act
    ax.boxplot([1, 2, 3], vert=vert)
    fr.save(figure, output)
    restored, replayed = fr.reproduce(output.with_suffix(".yaml"))
    restored_line = replayed.lines[0]
    appearances = [
        (artist.get_color(), artist.get_linewidth()) for artist in (line, restored_line)
    ]
    fr.close(restored)
    fr.close(figure)
    # Assert
    assert appearances == [("#C45C22", 2.5)] * 2


def test_restyling_a_boxplot_does_not_recolor_unrelated_lines():
    # Arrange
    fr.load_style("SCITEX")
    figure, ax = fr.subplots()
    box = ax.boxplot([1, 2, 3])
    (line,) = ax.plot([0, 2], [4, 4], color="#C45C22")
    # Act
    fr.apply_style(ax.ax, {"boxplot_median_color": "#492C84"})
    colors = (box["medians"][0].get_color(), line.get_color())
    fr.close(figure)
    # Assert
    assert colors == ("#492C84", "#C45C22")


def test_unfilled_box_keeps_explicit_style_on_save_and_replay(tmp_path):
    # Arrange
    fr.load_style("SCITEX")
    figure, ax = fr.subplots()
    result = ax.boxplot(
        [1, 2, 3], patch_artist=False, boxprops={"color": "#492C84", "linewidth": 3}
    )
    output = tmp_path / "unfilled-box.png"
    # Act
    fr.save(figure, output)
    restored, replayed = fr.reproduce(output.with_suffix(".yaml"))
    artists = (result["boxes"][0], replayed.lines[0])
    appearances = [(artist.get_color(), artist.get_linewidth()) for artist in artists]
    fr.close(restored)
    fr.close(figure)
    # Assert
    assert appearances == [("#492C84", 3)] * 2
