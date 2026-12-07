"""SCITEX line widths: data 0.32 mm, dense traces 0.12 mm, axes 0.2 mm."""

import pytest


def _plot(**kwargs):
    import numpy as np

    import figrecipe as fr

    fig, ax = fr.subplots()
    (line,) = ax.plot(np.arange(5), np.arange(5), **kwargs)
    return fig, ax, line


def test_ordinary_data_line_is_0_32_mm():
    # Arrange
    from figrecipe._utils._units import mm_to_pt

    expected = mm_to_pt(0.32)
    # Act
    _fig, _ax, line = _plot()
    # Assert
    assert line.get_linewidth() == pytest.approx(expected, rel=1e-3)


def test_signal_token_keeps_the_0_12_mm_hairline():
    # Arrange
    from figrecipe._utils._units import mm_to_pt

    expected = mm_to_pt(0.12)
    # Act
    _fig, _ax, line = _plot(lw="signal")
    # Assert
    assert line.get_linewidth() == pytest.approx(expected, rel=1e-3)


def test_axes_frame_stays_0_2_mm():
    # Arrange
    from figrecipe._utils._units import mm_to_pt

    expected = mm_to_pt(0.2)
    # Act
    _fig, ax, _line = _plot()
    # Assert
    assert ax.spines["left"].get_linewidth() == pytest.approx(expected, rel=1e-3)
