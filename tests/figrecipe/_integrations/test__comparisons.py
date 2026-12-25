"""Real results of scitex-stats: every comparison stands over its two groups."""

import warnings
from itertools import combinations

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._integrations import annotate_from_stats, from_scitex_stats
from figrecipe._integrations._comparisons import group_pairs

posthoc = pytest.importorskip("scitex_stats.posthoc")

NAMES = ["A", "B", "C", "D"]
_RNG = np.random.default_rng(4)
SAMPLES = [_RNG.normal(mean, 1, 10).tolist() for mean in (0, 0.9, 0.3, 2.5)]
ALL_PAIRS = list(combinations(range(4), 2))
WITH_THE_FIRST = [(0, 1), (0, 2), (0, 3)]


def _drawn_pairs(rows):
    """The bars under each mark, as (left, right)."""
    _, ax = fr.subplots()
    ax.bar(NAMES, [np.mean(sample) for sample in SAMPLES])
    artists = annotate_from_stats(ax, {"comparisons": rows})
    bars = [line for line in artists if len(getattr(line, "get_xdata", list)()) == 2]
    return sorted(
        {tuple(sorted(float(x) for x in b.get_xdata())) for b in bars}
        - {(float(i), float(i)) for i in range(4)}
    )


@pytest.mark.parametrize(
    "method, pairs",
    [
        ("tukey", ALL_PAIRS),
        ("games_howell", ALL_PAIRS),
        ("dunn", ALL_PAIRS),
        ("dunnett", WITH_THE_FIRST),
    ],
)
def test_posthoc_test_marks_stand_over_the_pairs(method, pairs):
    # Arrange
    result = posthoc.posthoc_test(SAMPLES, group_names=NAMES, method=method)
    # Act
    drawn = _drawn_pairs(result["comparisons"])
    # Assert
    assert drawn == pairs


@pytest.mark.parametrize("test", ["posthoc_tukey", "posthoc_games_howell"])
def test_single_posthoc_functions_name_every_pair(test):
    # Arrange
    rows = getattr(posthoc, test)(SAMPLES, NAMES, return_as="dict")
    # Act
    drawn = _drawn_pairs(rows)
    # Assert
    assert drawn == ALL_PAIRS


def test_dunnett_names_every_treatment_and_the_control():
    # Arrange
    rows = posthoc.posthoc_dunnett(
        SAMPLES[0], SAMPLES[1:], NAMES[1:], control_name="A", return_as="dict"
    )
    # Act
    drawn = _drawn_pairs(rows)
    # Assert
    assert drawn == WITH_THE_FIRST


@pytest.mark.parametrize("test", ["anova", "welch_anova", "kruskal", "friedman"])
def test_run_posthoc_names_every_pair(test):
    # Arrange
    result = posthoc.run_posthoc(SAMPLES, test, group_names=NAMES, when="always")
    # Act
    drawn = _drawn_pairs(result["comparisons"])
    # Assert
    assert drawn == ALL_PAIRS


def test_the_groups_survive_the_conversion():
    # Arrange
    result = posthoc.posthoc_test(SAMPLES, group_names=NAMES)
    # Act
    converted = from_scitex_stats(result["comparisons"])
    # Assert
    assert _drawn_pairs(converted["comparisons"]) == ALL_PAIRS


def test_a_converted_comparison_is_named_after_its_groups():
    # Arrange
    result = posthoc.posthoc_test(SAMPLES, group_names=NAMES)
    # Act
    converted = from_scitex_stats(result["comparisons"])
    # Assert
    assert converted["comparisons"][1]["name"] == "A vs C"


@pytest.mark.parametrize("groups", [3, "AB", [[1.0, 2.0], [3.0, 4.0]], None])
def test_groups_that_are_no_names_are_passed_over(groups):
    # Arrange
    comparison = {"groups": groups, "name": "A vs B", "p_value": 0.01}
    # Act
    pairs = group_pairs(comparison)
    # Assert
    assert pairs == [("A", "B")]


def test_the_default_variable_names_are_no_group_names():
    # Arrange
    comparison = {"var_x": "x", "var_y": "y", "p_value": 0.01}
    # Act
    pairs = group_pairs(comparison)
    # Assert
    assert pairs == []


def test_an_unnamed_group_is_said_with_the_names_of_the_pair():
    # Arrange
    _, ax = fr.subplots()
    ax.bar(["A", "B"], [1, 2])
    rows = [{"group1": "A", "group2": "Z", "p_value": 0.01}]
    # Act
    with warnings.catch_warnings(record=True) as heard:
        warnings.simplefilter("always")
        annotate_from_stats(ax, {"comparisons": rows})
    # Assert
    assert any("'A vs Z'" in str(w.message) for w in heard)


# EOF
