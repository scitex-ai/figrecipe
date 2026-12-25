#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confidence interval of a mean."""

import numpy as np

__all__ = ["mean_ci_half_width"]


def mean_ci_half_width(values, percent: float = 95.0, axis: int = 0) -> np.ndarray:
    """Half width of the confidence interval of the mean: ``t * SD / sqrt(n)``.

    ``t`` is the two-sided value of Student's t distribution with ``n - 1``
    degrees of freedom, and SD the standard deviation of the sample (``n - 1``
    in the denominator).

    Parameters
    ----------
    values : array-like
        The samples. NaN is a missing value: ``n`` is counted for each point.
    percent : float
        Confidence level in percent, between 0 and 100 (both excluded).
    axis : int
        Axis along which the samples are.

    Returns
    -------
    np.ndarray
        The half width for each point. NaN where there are fewer than two
        values, because one value gives no interval.
    """
    from scipy import stats

    if not 0 < percent < 100:
        raise ValueError(
            f"A confidence level is between 0 and 100 percent, not {percent}. "
            "For the range of the samples use shaded lines with their "
            "minimum and maximum."
        )

    values = np.asarray(values, dtype=float)
    n = np.sum(~np.isnan(values), axis=axis)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = np.nansum(values, axis=axis, keepdims=True) / np.expand_dims(n, axis)
        variance = np.nansum((values - mean) ** 2, axis=axis) / (n - 1)
        half_width = stats.t.ppf(0.5 + percent / 200, n - 1) * np.sqrt(variance / n)
    return np.where(n > 1, half_width, np.nan)


# EOF
