#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replay for figrecipe's ``stx_*`` scitex-compat plot methods.

These methods (recorded as ``stx_scatter_hist``, ``stx_raster``, ...) are
implemented as *functions* that take a plain matplotlib ``Axes`` as the first
argument (see ``figrecipe._scitex_compat``).  On replay the target is a raw
matplotlib axes (e.g. the ``add_axes`` panel created by mm-composition), which
does NOT carry the ``stx_*`` methods that ``RecordingAxes`` exposes — so a
plain ``getattr(ax, "stx_scatter_hist")`` dispatch returns ``None`` and the
call is silently dropped.  This module dispatches such calls to the underlying
compat functions so the plot (and any marginal axes it creates internally via
``make_axes_locatable``) is faithfully reconstructed.
"""

from typing import Any, Callable, Dict, Optional

from matplotlib.axes import Axes

from .._host._hosting import HostRefusal
from .._recorder import CallRecord
from ._warnings import ReplayFailureWarning


def _resolve_stx_function(method_name: str) -> Optional[Callable]:
    """Return the compat function for an ``stx_*`` method name, or None."""
    # Import lazily so optional deps don't break import of this module.
    try:
        from .._scitex_compat import _heatmap, _scientific, _shaded_lines, _simple
    except Exception:
        return None

    registry: Dict[str, Callable] = {}
    for module in (_scientific, _shaded_lines, _simple, _heatmap):
        for name in dir(module):
            if name.startswith("stx_"):
                registry[name] = getattr(module, name)
    return registry.get(method_name)


def _replay_mean_ci_without_level(ax: Axes, values_2d, xx=None, perc=100, **kwargs):
    """Draw an old ``stx_mean_ci`` recipe with ``perc`` 0 or 100 as it was saved.

    Until 0.57.2 the band went from one percentile of the samples to another, so
    these two levels were accepted. They are no levels of a confidence interval
    of a mean, and new calls refuse them; an old recipe keeps its line and band.
    """
    import warnings

    import numpy as np

    from .._scitex_compat._shaded_lines import _format_sample_size, stx_shaded_line

    warnings.warn(
        f"stx_mean_ci: perc={perc:g} is no confidence level of a mean. The band of "
        "this old recipe is drawn as it was saved: "
        + ("the range of the samples." if perc else "without a width."),
        UserWarning,
        stacklevel=2,
    )
    values = np.asarray(values_2d, dtype=float)
    xx = np.arange(values.shape[-1]) if xx is None else np.asarray(xx)
    middle = lower = upper = values
    if values.ndim > 1:
        middle = np.nanmean(values, axis=0)
        lower, upper = np.nanpercentile(values, (50 - perc / 2, 50 + perc / 2), axis=0)
    if kwargs.get("label"):
        band = "range of the samples" if perc else "no CI"
        sizes = _format_sample_size(values)
        kwargs["label"] = f"{kwargs['label']} ($n$={sizes}, {band})"
    return stx_shaded_line(ax, xx, lower, middle, upper, **kwargs)


def replay_stx_call(
    ax: Axes, call: CallRecord, result_cache: Optional[Dict[str, Any]] = None
) -> Any:
    """Replay an ``stx_*`` compat call on a (possibly raw) matplotlib axes.

    Parameters
    ----------
    ax : Axes
        Target matplotlib axes (raw or RecordingAxes-wrapped).
    call : CallRecord
        The recorded ``stx_*`` call.
    result_cache : dict, optional
        Cache mapping call_id -> result (for reference resolution).

    Returns
    -------
    Any
        Result of the compat function, or None if it could not be replayed.
    """
    from ._reconstruct import reconstruct_kwargs, reconstruct_value

    func = _resolve_stx_function(call.function)
    # Prefer a bound method when the axes already exposes it (RecordingAxes);
    # this keeps behaviour identical to direct reproduce for wrapped axes.
    bound = getattr(ax, call.function, None)

    if func is None and bound is None:
        return None

    args = []
    for arg_data in call.args:
        args.append(reconstruct_value(arg_data, result_cache))
    kwargs = reconstruct_kwargs(call.kwargs)
    if call.function == "stx_mean_ci" and kwargs.get("perc") in (0, 100):
        func = _replay_mean_ci_without_level

    try:
        if bound is not None and func is None:
            return bound(*args, **kwargs)
        # Compat functions take the raw mpl axes as the first positional arg.
        mpl_ax = ax._ax if hasattr(ax, "_ax") else ax
        return func(mpl_ax, *args, **kwargs)
    except HostRefusal:
        raise
    except Exception as e:
        import warnings

        warnings.warn(
            f"Failed to replay {call.function}: {e}", ReplayFailureWarning
        )
        return None


__all__ = ["replay_stx_call"]

# EOF
