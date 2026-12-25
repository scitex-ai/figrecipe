"""Marks of annotate_from_stats stand over the groups that were compared.

The right places are read off the bars drawn in each test, not computed.
"""

import warnings

import figrecipe as fr
from figrecipe._integrations import annotate_from_stats, from_scitex_stats

A_WITH_B_AND_C = {
    "comparisons": [
        {"name": "A vs B", "p_value": 0.6, "stars": "ns"},
        {"name": "A vs C", "p_value": 0.0001, "stars": "***"},
    ]
}


def bars(*args, **kwargs):
    _, ax = fr.subplots()
    ax.bar(*args, **kwargs)
    return ax


def annotate(ax, stats, **kwargs):
    """The marks as (x1, x2, text), and the warnings of annotate_from_stats."""
    with warnings.catch_warnings(record=True) as heard:
        warnings.simplefilter("always")
        artists = annotate_from_stats(ax, stats, **kwargs)
    # Every mark is three lines (tip, bar, tip) and one text.
    marks = [
        (*(float(x) for x in artists[i + 1].get_xdata()), artists[i + 3].get_text())
        for i in range(0, len(artists), 4)
    ]
    said = " ".join(str(w.message) for w in heard)
    return marks, said if "annotate_from_stats" in said else ""


def test_marks_stand_over_the_named_bars():
    # Arrange
    ax = bars(["A", "B", "C"], [1, 1.1, 3])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert marks == [(0, 1, "n.s."), (0, 2, "***")]


def test_named_bars_give_no_warning():
    # Arrange
    ax = bars(["A", "B", "C"], [1, 1.1, 3])
    # Act
    _, said = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert said == ""


def test_marks_follow_bars_in_another_order():
    # Arrange
    ax = bars([1, 2, 3], [3, 1.1, 1], tick_label=["C", "B", "A"])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert marks == [(3, 2, "n.s."), (3, 1, "***")]


def test_marks_stand_over_the_boxes_of_a_boxplot():
    # Arrange
    _, ax = fr.subplots()
    ax.boxplot([[1, 2, 3], [2, 3, 4], [7, 8, 9]], tick_labels=["A", "B", "C"])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert marks == [(1, 2, "n.s."), (1, 3, "***")]


def test_groups_without_tick_labels_are_counted_in_order_of_appearance():
    # Arrange
    ax = bars([0, 1, 2], [1, 1.1, 3])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert marks == [(0, 1, "n.s."), (0, 2, "***")]


def test_assumed_positions_are_named_in_a_warning():
    # Arrange
    ax = bars([0, 1, 2], [1, 1.1, 3])
    # Act
    _, said = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert "A=0, B=1, C=2" in said


def test_a_single_comparison_without_names_stands_on_0_and_1():
    # Arrange
    ax = bars([0, 1], [1, 3])
    # Act
    marks, _ = annotate(ax, from_scitex_stats({"p_value": 0.003}))
    # Assert
    assert marks == [(0, 1, "**")]


def test_several_comparisons_without_names_get_no_marks():
    # Arrange
    ax = bars([0, 1, 2], [1, 2, 3])
    # Act
    marks, _ = annotate(ax, from_scitex_stats([{"p_value": 0.003}, {"p_value": 0.6}]))
    # Assert
    assert marks == []


def test_a_group_that_is_not_on_the_axis_gets_no_mark():
    # Arrange
    ax = bars(["A", "B"], [1, 1.1])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C)
    # Assert
    assert marks == [(0, 1, "n.s.")]


def test_a_group_missing_in_positions_is_named_in_a_warning():
    # Arrange
    ax = bars([0, 1, 2], [1, 1.1, 3])
    # Act
    _, said = annotate(ax, A_WITH_B_AND_C, positions={"A": 0, "B": 1})
    # Assert
    assert "'A vs C'" in said


def test_given_positions_go_before_the_tick_labels():
    # Arrange
    ax = bars(["A", "B", "C"], [1, 1.1, 3])
    # Act
    marks, _ = annotate(ax, A_WITH_B_AND_C, positions={"A": 2, "B": 1, "C": 0})
    # Assert
    assert marks == [(2, 1, "n.s."), (2, 0, "***")]


def test_x_values_of_a_comparison_go_before_the_tick_labels():
    # Arrange
    ax = bars(["A", "B", "C"], [1, 1.1, 3])
    stats = {"comparisons": [{"name": "A vs B", "p_value": 0.6, "x1": 1, "x2": 2}]}
    # Act
    marks, _ = annotate(ax, stats)
    # Assert
    assert marks == [(1, 2, "n.s.")]


def test_groups_survive_the_conversion_of_a_result():
    # Arrange
    ax = bars(["A", "B", "C"], [1, 1.1, 3])
    result = {"name": "t-test", "groups": ["A", "C"], "p_value": 0.0001}
    # Act
    marks, _ = annotate(ax, from_scitex_stats(result))
    # Assert
    assert marks == [(0, 2, "***")]


def test_marks_keep_their_places_when_the_figure_is_reproduced(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.bar(["A", "B", "C"], [1, 1.1, 3])
    annotate_from_stats(ax, A_WITH_B_AND_C)
    fr.save(fig, tmp_path / "marks.png", verbose=False)
    # Act
    _, again = fr.reproduce(tmp_path / "marks.yaml")
    # Assert
    assert [t.get_position()[0] for t in again.texts] == [0.5, 1.0]


# EOF
