"""Real post-hoc and corrected results: the mark says what the test decided.

In the samples below single comparisons have p < 0.05 before the correction,
and none after it. The results come from scitex-stats, not from this file.
"""

import warnings
from itertools import combinations

import numpy as np
import pytest

import figrecipe as fr
from figrecipe._annotations import StatResult
from figrecipe._integrations import (
    annotate_from_stats,
    from_scitex_stats,
    load_stats_bundle,
)
from figrecipe._integrations._verdicts import mark_text, shown_p_value, shown_stars
from figrecipe._wrappers._caption_generator import format_comparison

posthoc = pytest.importorskip("scitex_stats.posthoc")
correct = pytest.importorskip("scitex_stats.correct")

NAN = float("nan")
NAMES = ["A", "B", "C", "D"]
_MEANS = (0, 0.9, 0.3, 0.1)
METHODS = ["tukey", "games_howell", "dunn", "dunnett"]


def _samples(seed):
    rng = np.random.default_rng(seed)
    return [rng.normal(mean, 1, 10).round(2).tolist() for mean in _MEANS]


#: The seeds for which a correction takes a star away.
SEEDS = {"tukey": 4, "games_howell": 4, "dunn": 3, "dunnett": 30}


def _posthoc(method):
    return posthoc.posthoc_test(
        _samples(SEEDS[method]), group_names=NAMES, method=method
    )


def _t_tests():
    from scitex_stats.tests.parametric import test_ttest_ind as t_test

    groups = [np.array(sample) for sample in _samples(4)]
    return [
        t_test(groups[i], groups[j], var_x=NAMES[i], var_y=NAMES[j])
        for i, j in combinations(range(4), 2)
    ]


def _texts(stats, **kwargs):
    """What stands over the brackets."""
    _, ax = fr.subplots()
    ax.bar(NAMES, [1, 2, 3, 4])
    annotate_from_stats(ax, stats, **kwargs)
    return [text.get_text() for text in ax._ax.texts]


def _heard(call, *args):
    with warnings.catch_warnings(record=True) as heard:
        warnings.simplefilter("always")
        call(*args)
    return " ".join(str(w.message) for w in heard)


@pytest.mark.parametrize("method", METHODS)
def test_the_sample_has_a_star_before_the_correction(method):
    # Arrange
    # Act
    rows = _posthoc(method)["comparisons"]
    # Assert
    assert min(r["p_value"] for r in rows) < 0.05 < min(r["p_adj"] for r in rows)


@pytest.mark.parametrize("method", METHODS)
def test_no_star_is_drawn_for_a_posthoc_result_that_does_not_reject(method):
    # Arrange
    result = _posthoc(method)
    # Act
    texts = _texts(result)
    # Assert
    assert texts == ["n.s."] * len(result["comparisons"])


@pytest.mark.parametrize("method", METHODS)
def test_the_p_value_drawn_is_the_adjusted_one(method):
    # Arrange
    result = _posthoc(method)
    # Act
    texts = _texts(result, style="p_value")
    # Assert
    assert [float(t.split("= ")[1]) for t in texts] == [
        pytest.approx(row["p_adj"], abs=5e-4) for row in result["comparisons"]
    ]


@pytest.mark.parametrize("method", METHODS)
def test_conversion_keeps_every_comparison_with_its_adjusted_p_value(method):
    # Arrange
    result = _posthoc(method)
    # Act
    converted = from_scitex_stats(result)["comparisons"]
    # Assert
    assert [c["p_value"] for c in converted] == [
        row["p_adj"] for row in result["comparisons"]
    ]


def test_a_converted_result_is_drawn_like_the_result_itself():
    # Arrange
    result = _posthoc("tukey")
    # Act
    texts = _texts(from_scitex_stats(result))
    # Assert
    assert texts == ["n.s."] * 6


@pytest.mark.parametrize(
    "correction", ["correct_holm", "correct_bonferroni", "correct_fdr", "correct_sidak"]
)
def test_a_corrected_result_carries_no_star_of_the_single_test(correction):
    # Arrange
    rows = getattr(correct, correction)(_t_tests())
    rows = rows if isinstance(rows, list) else rows.to_dict("records")
    # Act
    texts = _texts({"comparisons": rows})
    # Assert
    assert not any("*" in text for text in texts)


def test_single_t_tests_are_converted_with_their_p_value():
    # Arrange
    tests = _t_tests()
    # Act
    converted = from_scitex_stats(tests)["comparisons"]
    # Assert
    assert [c["p_value"] for c in converted] == [t["pvalue"] for t in tests]


def test_single_t_tests_keep_their_stars():
    # Arrange
    tests = _t_tests()
    # Act
    converted = from_scitex_stats(tests)["comparisons"]
    # Assert
    assert [c["stars"] for c in converted] == [t["stars"] for t in tests]


@pytest.mark.parametrize("return_as", ["dict", "dataframe"])
@pytest.mark.parametrize("test", ["posthoc_tukey", "posthoc_games_howell"])
def test_the_tables_of_single_posthoc_functions_are_read(test, return_as):
    # Arrange
    table = getattr(posthoc, test)(_samples(4), NAMES, return_as=return_as)
    # Act
    texts = _texts(from_scitex_stats(table))
    # Assert
    assert texts == ["n.s."] * 6


def test_a_clear_dunnett_difference_gets_its_stars():
    # Arrange
    treatment = [value + 10 for value in _samples(4)[1]]
    table = posthoc.posthoc_dunnett(
        _samples(4)[0], [treatment], ["B"], control_name="A", return_as="dict"
    )
    # Act
    texts = _texts(from_scitex_stats(table))
    # Assert
    assert texts == ["***"]


def test_run_posthoc_is_read_with_its_adjusted_p_values():
    # Arrange
    result = posthoc.run_posthoc(
        _samples(3), "kruskal", group_names=NAMES, when="always"
    )
    # Act
    converted = from_scitex_stats(result)["comparisons"]
    # Assert
    assert [c["p_value"] for c in converted] == [
        row["p_adjusted"] for row in result["comparisons"]
    ]


@pytest.mark.parametrize(
    ("row", "p_value"),
    [
        ({"pvalue_adjusted": 0.4, "p_adj": 0.3, "pvalue": 0.2, "p_value": 0.1}, 0.4),
        ({"p_adj": 0.3, "pvalue": 0.2, "p_value": 0.1}, 0.3),
        ({"pvalue": 0.2, "p_value": 0.1}, 0.2),
        ({"pvalue_adjusted": float("nan"), "pvalue": 0.2}, None),
        ({"pvalue_adjusted": float("nan"), "p_adj": 0.3, "pvalue": 0.2}, 0.3),
        ({"p_value": 0.01, "p_adjusted": None}, None),
        ({"p_value": 0.01, "p_adj": "0.3"}, 0.3),
        ({"p_value": 0.01, "p_corr": 0.3, "p_adjust": "holm"}, 0.3),
        ({"p_value": 0.01, "corrected": True, "p_corrected": False}, 0.01),
        ({"p_unadjusted": 0.01, "p_adjusted": None}, None),
    ],
)
def test_the_adjusted_p_value_goes_first(row, p_value):
    # Arrange
    # Act
    shown = shown_p_value(row)
    # Assert
    assert shown == p_value


@pytest.mark.parametrize(
    ("row", "stars"),
    [
        ({"p_value": 0.03, "stars": "*"}, "*"),
        ({"p_value": 0.0001, "stars": "****"}, "****"),
        ({"p_value": 0.03, "stars": "p < .05"}, "p < .05"),
        ({"p_value": 0.03, "p_adj": 0.2, "stars": "*"}, "ns"),
        ({"p_value": 0.0001, "stars": "*"}, "***"),
        ({"p_value": 0.03, "reject": False}, "ns"),
        ({"p_value": 0.03, "significant": True, "rejected": False}, "ns"),
        ({"p_value": 0.07, "reject": True}, ""),
        ({"stars": "**"}, "**"),
        ({"stars": "**", "reject": False}, "ns"),
        ({"p_value": 0.03, "rejected": 0}, "ns"),
        ({"p_value": 0.03, "p_adj": 0.2, "formatted": "t = 2.9, p = 0.03, *"}, "ns"),
        ({"p_value": 0.01, "p_adj": NAN, "stars": "*"}, ""),
        ({"p_value": NAN, "p_adj": NAN, "stars": "ns", "reject": False}, ""),
    ],
)
def test_stars_agree_with_the_p_value_and_the_verdict(row, stars):
    # Arrange
    # Act
    shown = shown_stars(row)
    # Assert
    assert shown == stars


@pytest.mark.parametrize(
    "key",
    ["p_corrected", "pvalue_corrected", "pvals_corrected", "p_value_adjusted"]
    + ["padj", "p-corr", "p.adjust", "p_holm", "p-tukey", "q_value", "adj.P.Val"],
)
def test_an_adjusted_p_value_is_found_under_the_names_of_other_packages(key):
    # Arrange
    row = {"p_value": 0.01, key: 0.2}
    # Act
    shown = shown_p_value(row)
    # Assert
    assert shown == 0.2


UNDEFINED = [{"p_adj": NAN}, {"p_adj": None}, {"pvalue_adjusted": NAN, "stars": "*"}]


@pytest.mark.parametrize("adjusted", UNDEFINED)
@pytest.mark.parametrize("style", ["stars", "p_value", "both"])
def test_nothing_is_drawn_for_an_adjusted_value_without_a_number(adjusted, style):
    # Arrange
    row = {"name": "A vs B", "p_value": 0.01, **adjusted}
    # Act
    texts = _texts({"comparisons": [row]}, style=style)
    # Assert
    assert texts == []


@pytest.mark.parametrize("adjusted", UNDEFINED)
@pytest.mark.parametrize(
    "call", [from_scitex_stats, lambda row: _texts({"comparisons": [row]})]
)
def test_an_adjusted_value_without_a_number_is_said(adjusted, call):
    # Arrange
    row = {"name": "A vs B", "p_value": 0.01, **adjusted}
    # Act
    said = _heard(call, row)
    # Assert
    assert "'A vs B' holds no number as its adjusted p value" in said


def test_a_stat_result_refuses_an_adjusted_value_without_a_number():
    # Arrange
    row = {"p_value": 0.01, "p_adj": NAN}
    # Act
    refusal = pytest.raises(KeyError, match="holds no number as its adjusted")
    # Assert
    with refusal:
        StatResult.from_mapping(row)


@pytest.mark.parametrize("adjusted", UNDEFINED)
def test_a_caption_has_no_p_value_for_an_adjusted_value_without_a_number(adjusted):
    # Arrange
    row = {"name": "A vs B", "p_value": 0.01, **adjusted}
    # Act
    text = format_comparison(row)
    # Assert
    assert text == "A vs B"


@pytest.mark.parametrize("correction", ["correct_holm", "correct_fdr"])
def test_a_test_that_could_not_be_computed_gets_no_mark(correction):
    # Arrange
    tests = _t_tests()[:2]
    tests[0]["pvalue"] = NAN
    # Act
    rows = getattr(correct, correction)(tests)
    # Assert
    assert len(_texts({"comparisons": rows})) == 1


def test_a_correction_beside_a_nested_result_is_read():
    # Arrange
    result = {"name": "A vs B", "results": {"p_value": 0.01, "stars": "*"}}
    # Act
    converted = from_scitex_stats({**result, "pvalue_adjusted": 0.2})
    # Assert
    assert [(c["p_value"], c["stars"]) for c in converted["comparisons"]] == [
        (0.2, "ns")
    ]


#: One comparison as scitex-stats 1.5.0 and 1.6.0 write it, and without stars.
_ROW = {"group1": "A", "group2": "B", "p_value": 0.3, "p_adj": 0.5, "reject": False}
SOURCES = {
    "scitex-stats 1.5.0": _ROW,
    "scitex-stats 1.6.0": {
        **_ROW,
        "pvalue_adjusted": 0.5,
        "significant": False,
        "pstars": "ns",
    },
    "no stars, no verdict": {"name": "A vs B", "p_value": 0.5},
    "stars of a t test": {"name": "A vs B", "pvalue": 0.5, "stars": "ns"},
    "written NS": {"name": "A vs B", "p_value": 0.5, "stars": "NS"},
}


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize(
    "convert", [lambda rows: {"comparisons": rows}, from_scitex_stats]
)
@pytest.mark.parametrize(
    ("style", "expected"), [("stars", "n.s."), ("both", r"n.s. ($\it{p}$ = 0.500)")]
)
def test_not_significant_has_one_spelling_in_a_figure(source, convert, style, expected):
    # Arrange
    rows = [SOURCES[source]]
    # Act
    texts = _texts(convert(rows), style=style)
    # Assert
    assert texts == [expected]


@pytest.mark.parametrize("carried", [{}, {"stars": "*"}, {"pstars": "*"}])
@pytest.mark.parametrize(
    "convert", [lambda rows: {"comparisons": rows}, from_scitex_stats]
)
def test_stars_have_one_weight_in_a_figure(carried, convert):
    # Arrange
    _, ax = fr.subplots()
    ax.bar(NAMES, [1, 2, 3, 4])
    rows = convert([{"name": "A vs B", "p_value": 0.03, **carried}])
    # Act
    annotate_from_stats(ax, rows)
    # Assert
    assert [(t.get_text(), t.get_weight()) for t in ax._ax.texts] == [("*", "bold")]


def test_a_rejection_above_0_05_is_drawn_as_its_p_value():
    # Arrange
    row = {"p_value": 0.07, "reject": True}
    # Act
    text = mark_text(row)
    # Assert
    assert text == r"$\it{p}$ = 0.070"


def test_stars_beside_a_p_value_follow_the_verdict_too():
    # Arrange
    row = {"p_value": 0.03, "reject": False}
    # Act
    text = mark_text(row, "both")
    # Assert
    assert text == r"n.s. ($\it{p}$ = 0.030)"


def test_wrong_stars_in_a_result_are_said():
    # Arrange
    rows = {"comparisons": [{"name": "A vs B", "p_adj": 0.2, "stars": "*"}]}
    # Act
    said = _heard(_texts, rows)
    # Assert
    assert "do not agree" in said


def test_a_comparison_without_a_p_value_is_said():
    # Arrange
    rows = {"comparisons": [{"name": "A vs B"}]}
    # Act
    said = _heard(_texts, rows)
    # Assert
    assert "'A vs B' has no p value" in said


def test_a_result_without_a_p_value_is_said_by_the_conversion():
    # Arrange
    result = {"name": "A vs B", "statistic": 2.0}
    # Act
    said = _heard(from_scitex_stats, result)
    # Assert
    assert "'A vs B' has no p value" in said


def test_a_stat_result_takes_the_adjusted_p_value():
    # Arrange
    row = _posthoc("tukey")["comparisons"][0]
    # Act
    result = StatResult.from_mapping(row)
    # Assert
    assert result.p_value == row["p_adj"]


def test_a_caption_names_the_adjusted_p_value():
    # Arrange
    row = {"group1": "A", "group2": "B", "p_value": 0.016, "p_adj": 0.071}
    # Act
    text = format_comparison(row)
    # Assert
    assert text == "A vs B (p=0.071)"


@pytest.fixture
def saved_results(tmp_path):
    """A readable result, and one that scitex-stats could not read."""
    pytest.importorskip("scitex_io.bundle")
    from scitex_stats import save_stats

    known = {"name": "A vs B", "method": "t", "p_value": 0.003, "statistic": 3.1}
    lost = {"name": "A vs C", "method": "t", "p_value": 1.0, "statistic": 0.0}
    return save_stats([known, lost], tmp_path / "results.zip", as_zip=True)


def test_a_saved_result_is_loaded(saved_results):
    # Arrange
    # Act
    loaded = load_stats_bundle(saved_results)["comparisons"]
    # Assert
    assert [(c["name"], c["stars"]) for c in loaded] == [
        ("A vs B", "**"),
        ("A vs C", "ns"),
    ]


def test_only_a_result_that_may_be_lost_is_warned_of(saved_results):
    # Arrange
    # Act
    said = _heard(load_stats_bundle, saved_results)
    # Assert
    assert ("'A vs C' holds" in said, "'A vs B' holds" in said) == (True, False)


# EOF
