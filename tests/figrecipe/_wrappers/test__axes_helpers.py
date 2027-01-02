"""Smoke import mirror for figrecipe._wrappers._axes_helpers.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import__wrappers__axes_helpers_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe._wrappers._axes_helpers"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def test_lw_signal_token_resolves_to_signal_width_pt():
    """lw='signal' maps to the SCITEX style's signal width in points."""
    # Arrange
    import figrecipe as fr
    from figrecipe._utils._units import mm_to_pt
    from figrecipe._wrappers._axes_helpers import _resolve_signal_linewidth_token

    fr.load_style("SCITEX")
    expected_pt = mm_to_pt(0.12)  # SCITEX signal_linewidth_mm
    # Act
    out = _resolve_signal_linewidth_token({"lw": "signal"})
    # Assert
    assert abs(out["lw"] - expected_pt) < 1e-6


def test_linewidth_signal_token_resolves_to_signal_width_pt():
    """linewidth='signal' maps to the SCITEX style's signal width in points."""
    # Arrange
    import figrecipe as fr
    from figrecipe._utils._units import mm_to_pt
    from figrecipe._wrappers._axes_helpers import _resolve_signal_linewidth_token

    fr.load_style("SCITEX")
    expected_pt = mm_to_pt(0.12)
    # Act
    out = _resolve_signal_linewidth_token({"linewidth": "signal"})
    # Assert
    assert abs(out["linewidth"] - expected_pt) < 1e-6


def test_numeric_linewidth_passes_through_token_resolver():
    """Numeric linewidths are left untouched by the token resolver."""
    # Arrange
    from figrecipe._wrappers._axes_helpers import _resolve_signal_linewidth_token

    kwargs = {"lw": 3.0}
    # Act
    out = _resolve_signal_linewidth_token(kwargs)
    # Assert
    assert out["lw"] == 3.0


def test_reproduce_keeps_axis_math_fonts_when_default_changes(tmp_path):
    # Arrange
    import matplotlib as mpl
    from click.testing import CliRunner
    from matplotlib import pyplot as plt

    import figrecipe as fr
    from figrecipe._cli import main

    source = tmp_path / "source.png"
    replay = tmp_path / "replay.png"
    with mpl.rc_context():
        mpl.rcParams["mathtext.fontset"] = "dejavusans"
        fig, ax = fr.subplots()
        try:
            mpl.rcParams["mathtext.fontset"] = "stix"
            ax.plot([0, 1, 2, 3], [0, 1, 4, 9])
            ax.set_xlabel(r"Time $t$ (s)", math_fontfamily="stixsans")
            ax.set_ylabel(r"$\Delta V_{\mathrm{rms}}^2$ (mV$^2$)")
            ax.set_title(
                r"$\frac{1}{2}\alpha t^{2}$",
                fontdict={"math_fontfamily": "cm"},
                loc="left",
            )
            fr.save(fig, source)
        finally:
            plt.close(fig.fig)

    # Act
    result = CliRunner().invoke(
        main, ["reproduce", str(source.with_suffix(".yaml")), "-o", str(replay)]
    )

    # Assert
    assert (result.exit_code, replay.read_bytes()) == (0, source.read_bytes()), (
        result.output
    )


@pytest.mark.parametrize(
    ("label", "kwargs"),
    [
        ("Time (s)", {}),
        (r"Price \$5 to \$10", {}),
        ("$literal$", {"parse_math": False}),
    ],
)
def test_recording_does_not_add_math_font_to_literal_labels(label, kwargs):
    # Arrange
    from matplotlib import pyplot as plt

    import figrecipe as fr

    fig, ax = fr.subplots()

    # Act
    try:
        ax.set_xlabel(label, **kwargs)
        entry = fig.record.axes["r0c0"].decorations[-1]
    finally:
        plt.close(fig.fig)

    # Assert
    assert (entry.function, "math_fontfamily" in entry.kwargs) == ("set_xlabel", False)
