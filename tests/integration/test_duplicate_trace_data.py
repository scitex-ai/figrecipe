"""Round trips for calls whose external data names would otherwise collide."""

import numpy as np
import pytest

import figrecipe as fr


@pytest.mark.parametrize("csv_format", ["separate", "single"])
@pytest.mark.parametrize("ids", [("fit", "fit"), ("fit.1", "fit_1")])
def test_save_preserves_data_when_trace_names_collide(tmp_path, csv_format, ids):
    # Arrange
    x = np.linspace(0, 1, 50)
    fig, ax = fr.subplots(axes_width_mm=100, axes_height_mm=80)
    ax.plot(x, x, id=ids[0])
    ax.plot(x, 1.3 * x, id=ids[1])
    # Act
    fr.save(fig, tmp_path / "fit.png", csv_format=csv_format, verbose=False)
    _, replayed_ax = fr.reproduce(tmp_path / "fit.yaml")
    # Assert
    assert [line.get_ydata()[-1] for line in replayed_ax.lines] == [1.0, 1.3]


@pytest.mark.parametrize("csv_format", ["separate", "single"])
def test_resave_keeps_linked_and_new_trace_data(tmp_path, csv_format):
    # Arrange
    x = np.linspace(0, 1, 50)
    fig, ax = fr.subplots(axes_width_mm=100, axes_height_mm=80)
    ax.plot(x, x, id="fit")
    fr.save(fig, tmp_path / "original.png", verbose=False)
    updated_fig, updated_ax = fr.reproduce(tmp_path / "original.yaml")
    updated_ax.plot(x, 1.3 * x, id="fit")
    # Act
    fr.save(updated_fig, tmp_path / "updated.png", csv_format=csv_format, verbose=False)
    _, replayed_ax = fr.reproduce(tmp_path / "updated.yaml")
    # Assert
    assert [line.get_ydata()[-1] for line in replayed_ax.lines] == [1.0, 1.3]
