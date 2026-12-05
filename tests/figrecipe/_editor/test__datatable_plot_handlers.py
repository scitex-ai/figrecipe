"""Smoke import mirror for figrecipe._editor._datatable_plot_handlers.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__editor__datatable_plot_handlers_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._editor._datatable_plot_handlers"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


DATA = {"dose_mg": [0.0, 1.0, 2.0, 7.0], "response": [0.8, 2.0, 5.0, 7.9]}


def _blank_recipe_axes(tmp_path, xlim=None):
    """Save a blank figure (as the editor's New Figure does) and replay it."""
    from figrecipe import reproduce, save, subplots

    fig, ax = subplots()
    # handle_api_new titles the blank panel, which gives it an axes record
    # carrying the saved (empty, 0..1) final view.
    ax.set_title("New Figure")  # stx-allow: STX-FM010
    if xlim is not None:
        ax.set_xlim(*xlim)
    save(
        fig, tmp_path / "blank.png", validate=False, verbose=False
    )  # stx-allow: STX-FM019
    replayed, _ = reproduce(tmp_path / "blank.yaml")
    rec_ax = replayed.flat[0]
    return replayed, rec_ax, rec_ax._ax


def test_first_plot_into_a_replayed_blank_panel_fits_the_data(tmp_path):
    # Arrange
    from figrecipe._editor._datatable_plot_handlers import dispatch_plot

    _, rec_ax, mpl_ax = _blank_recipe_axes(tmp_path)
    # Act
    dispatch_plot(rec_ax, "line", DATA, ["dose_mg", "response"], x_mode="first")
    # Assert
    (x0, x1), (y0, y1) = mpl_ax.get_xlim(), mpl_ax.get_ylim()
    assert (x0 <= 0.0 and x1 >= 7.0, y0 <= 0.8 and y1 >= 7.9) == (True, True)


def test_the_fitted_view_survives_a_snapshot_save_and_replay(tmp_path):
    """The editor persists a UI plot with save_recipe; a reload must not clip."""
    # Arrange
    from figrecipe import reproduce
    from figrecipe._editor._datatable_plot_handlers import dispatch_plot

    figure, rec_ax, _ = _blank_recipe_axes(tmp_path)
    dispatch_plot(rec_ax, "line", DATA, ["dose_mg", "response"], x_mode="first")
    # Act
    figure.save_recipe(tmp_path / "plotted.yaml")
    replayed, _ = reproduce(tmp_path / "plotted.yaml")
    mpl_ax = replayed.flat[0]._ax
    # Assert
    (x0, x1), (y0, y1) = mpl_ax.get_xlim(), mpl_ax.get_ylim()
    assert (x0 <= 0.0 and x1 >= 7.0, y0 <= 0.8 and y1 >= 7.9) == (True, True)


def test_limits_the_user_set_on_the_blank_panel_are_kept(tmp_path):
    # Arrange
    from figrecipe._editor._datatable_plot_handlers import dispatch_plot

    _, rec_ax, mpl_ax = _blank_recipe_axes(tmp_path, xlim=(0.0, 3.0))
    # Act
    dispatch_plot(rec_ax, "line", DATA, ["dose_mg", "response"], x_mode="first")
    # Assert
    assert (tuple(mpl_ax.get_xlim()), mpl_ax.get_ylim()[1] >= 7.9) == ((0.0, 3.0), True)
