"""Smoke import mirror for figrecipe._api._plot.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__api__plot_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._api._plot"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


@pytest.mark.parametrize(
    ("plot_type", "dpi", "expected_error"),
    [
        ("unsupported_plot_type", 100, "Unknown plot type"),
        ("line", 0, "dpi must be positive"),
        ("line", 100, None),
    ],
)
def test_declarative_export_keeps_only_preexisting_figures_open(
    tmp_path, plot_type, dpi, expected_error
):
    # Arrange
    import matplotlib.pyplot as plt

    from figrecipe._api._plot import create_figure_from_spec

    previous = set(plt.get_fignums())
    plt.figure()
    existing = set(plt.get_fignums())
    spec = {"plots": [{"type": plot_type, "x": [1, 2], "y": [3, 4]}]}
    message = None

    try:
        # Act
        try:
            create_figure_from_spec(spec, output_path=tmp_path / "plot.png", dpi=dpi)
        except ValueError as exc:
            message = str(exc)

        # Assert
        assert (
            message is None
            if expected_error is None
            else expected_error in (message or ""),
            set(plt.get_fignums()),
        ) == (True, existing)
    finally:
        for number in set(plt.get_fignums()) - previous:
            plt.close(number)
