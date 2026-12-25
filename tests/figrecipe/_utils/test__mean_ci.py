"""The confidence interval of a mean, against values from outside the code.

By hand for 1, 2, 3, 4, 5: mean 3, SD sqrt(2.5), SEM sqrt(0.5), and the t value
of 97.5 % with 4 degrees of freedom from a printed table is 2.776.
"""

import numpy as np
import pytest
from scipy import stats

import figrecipe as fr
from figrecipe._specialized_plots import mean_ci_line
from figrecipe._utils._mean_ci import mean_ci_half_width

ONE_TO_FIVE = np.array([[1.0], [2.0], [3.0], [4.0], [5.0]])
HALF_WIDTH_BY_HAND = 2.776 * 0.5**0.5


def scipy_interval(samples, level=0.95):
    return stats.t.interval(
        level, samples.shape[0] - 1, samples.mean(axis=0), stats.sem(samples, axis=0)
    )


def random_samples(n):
    return np.random.default_rng(n).normal(10, 2, (n, 7))


def test_half_width_is_the_one_worked_out_by_hand():
    # Arrange
    samples = ONE_TO_FIVE
    # Act
    half_width = mean_ci_half_width(samples)
    # Assert
    assert half_width[0] == pytest.approx(HALF_WIDTH_BY_HAND, abs=1e-3)


def test_missing_values_do_not_count_as_samples():
    # Arrange
    samples = np.vstack([ONE_TO_FIVE, [[np.nan]], [[np.nan]]])
    # Act
    half_width = mean_ci_half_width(samples)
    # Assert
    assert half_width[0] == pytest.approx(HALF_WIDTH_BY_HAND, abs=1e-3)


def test_one_value_gives_no_interval():
    # Arrange
    samples = np.array([[4.0]])
    # Act
    half_width = mean_ci_half_width(samples)
    # Assert
    assert np.isnan(half_width[0])


@pytest.mark.parametrize("percent", [0, 100, -5, 120])
def test_a_level_outside_0_to_100_is_refused(percent):
    # Arrange
    samples = ONE_TO_FIVE
    # Act
    expectation = pytest.raises(ValueError, match="confidence level")
    # Assert
    with expectation:
        mean_ci_half_width(samples, percent)


@pytest.mark.parametrize("n", [2, 3, 10, 400])
def test_stx_mean_ci_draws_the_lower_limit_of_scipy(n):
    # Arrange
    samples = random_samples(n)
    _, ax = fr.subplots()
    # Act
    _, data = ax.stx_mean_ci(samples)
    # Assert
    assert list(data["y_lower"]) == pytest.approx(list(scipy_interval(samples)[0]))


@pytest.mark.parametrize("n", [2, 3, 10, 400])
def test_stx_mean_ci_draws_the_upper_limit_of_scipy(n):
    # Arrange
    samples = random_samples(n)
    _, ax = fr.subplots()
    # Act
    _, data = ax.stx_mean_ci(samples)
    # Assert
    assert list(data["y_upper"]) == pytest.approx(list(scipy_interval(samples)[1]))


def test_the_painted_band_of_stx_mean_ci_is_the_interval():
    # Arrange
    samples = random_samples(10)
    _, ax = fr.subplots()
    # Act
    ax.stx_mean_ci(samples)
    # Assert
    painted = ax._ax.collections[0].get_paths()[0].vertices[:, 1]
    low, high = scipy_interval(samples)
    assert (painted.min(), painted.max()) == pytest.approx((low.min(), high.max()))


def test_stx_mean_ci_follows_the_asked_level():
    # Arrange
    samples = random_samples(10)
    _, ax = fr.subplots()
    # Act
    _, data = ax.stx_mean_ci(samples, perc=80)
    # Assert
    assert list(data["y_upper"]) == pytest.approx(list(scipy_interval(samples, 0.80)[1]))


def test_the_label_says_what_the_band_is():
    # Arrange
    _, ax = fr.subplots()
    # Act
    ax.stx_mean_ci(random_samples(10), label="A")
    # Assert
    assert ax._ax.lines[0].get_label() == "A ($n$=10, 95% CI of the mean)"


def test_the_label_of_a_single_sample_claims_no_interval():
    # Arrange
    _, ax = fr.subplots()
    # Act
    ax.stx_mean_ci([1.0, 2.0, 3.0], label="A")
    # Assert
    assert ax._ax.lines[0].get_label() == "A ($n$=1, no CI)"


def test_a_figure_with_a_single_sample_is_saved_and_checked(tmp_path):
    # Arrange
    fig, ax = fr.subplots()
    ax.stx_mean_ci([1.0, 2.0, 3.0], label="A")
    # Act
    fr.save(fig, tmp_path / "one.png", verbose=False)
    # Assert
    assert (tmp_path / "one.yaml").exists()


@pytest.mark.parametrize("n", [2, 3, 10, 400])
def test_mean_ci_line_draws_the_lower_limit_of_scipy(n):
    # Arrange
    samples = random_samples(n)
    _, ax = fr.subplots()
    # Act
    _, data = mean_ci_line(ax, np.arange(7), samples)
    # Assert
    assert list(data["y_lower"]) == pytest.approx(list(scipy_interval(samples)[0]))


def test_mean_ci_line_takes_samples_in_columns():
    # Arrange
    samples = random_samples(10)
    _, ax = fr.subplots()
    # Act
    _, data = mean_ci_line(ax, np.arange(7), samples.T, axis=1)
    # Assert
    assert list(data["y_upper"]) == pytest.approx(list(scipy_interval(samples)[1]))


def test_mean_ci_line_leaves_out_a_missing_value():
    # Arrange
    samples = np.vstack([ONE_TO_FIVE, [[np.nan]]])
    _, ax = fr.subplots()
    # Act
    _, data = mean_ci_line(ax, [0], samples)
    # Assert
    assert data["y_middle"][0] == pytest.approx(3.0)


def test_the_label_does_not_round_a_level_up_to_100():
    # Arrange
    _, ax = fr.subplots()
    # Act
    ax.stx_mean_ci(random_samples(10), perc=99.99999, label="A")
    # Assert
    assert "99.99999% CI" in ax._ax.lines[0].get_label()


# EOF
