#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Record ``ax.set(xticks=..., title=...)`` as the single calls it stands for."""

from matplotlib import cbook


def build_set_wrapper(recording_axes):
    """``ax.set(...)`` whose settings are kept in the recipe.

    matplotlib's own ``set`` calls ``set_<name>`` of the axes behind the
    recorder, so nothing of it was recorded: the labels, limits and ticks set
    this way were missing from the figure drawn again.
    """
    raw = recording_axes._ax

    def set(**kwargs):  # noqa: A001 - matplotlib's name
        recorded = recording_axes._recorder.DECORATION_METHODS
        results = []
        for name, value in cbook.normalize_kwargs(kwargs, raw).items():
            method = f"set_{name}"
            if method in recorded:
                results.append(getattr(recording_axes, method)(value))
            else:
                results.extend(raw.set(**{name: value}))
        return results

    return set


__all__ = ["build_set_wrapper"]

# EOF
