"""Smoke import mirror for figrecipe.styles._style_applier.

Auto-generated subpackage mirror placeholder; replace with real tests
as the module matures. Satisfies the src<->tests mirror audit rule.
"""

import pytest


def test_import_styles__style_applier_module():
    # Arrange
    # Arrange
    # Act
    # Assert
    module_path = "figrecipe.styles._style_applier"
    # Act
    mod = pytest.importorskip(module_path)
    # Assert
    assert mod.__name__ == module_path


def _cjk_or_skip():
    from figrecipe.styles._fonts import cjk_font, reset_cjk_font_cache

    reset_cjk_font_cache()
    cjk = cjk_font()
    if cjk is None:
        pytest.skip("no CJK font installed here")
    return cjk


def test_apply_style_mm_gives_a_left_title_the_cjk_fallback():
    """A loc='left' title lives in _left_title, which ax.title does not reach.

    The requested family has no CJK glyphs, so the left title's family must
    carry the installed CJK face or Japanese renders as tofu.
    """
    # Arrange
    from matplotlib.figure import Figure

    from figrecipe.styles._style_applier import apply_style_mm

    cjk = _cjk_or_skip()
    import matplotlib

    # Created while the default family has no CJK face (a recipe whose
    # rcparams name an uninstalled CJK font): the title artists inherit it.
    with matplotlib.rc_context({"font.family": ["DejaVu Sans"]}):
        axes = Figure().subplots()
    # Act
    apply_style_mm(axes, {"font_family": "DejaVu Sans"})
    axes.set_title("賃金改定の予定", loc="left")
    # Assert
    assert cjk in axes._left_title.get_fontfamily()


def test_apply_style_mm_sizes_the_offset_text():
    """"1e6" beside an axis kept the size of the moment its axes was made.

    For the first figure of a process that was matplotlib's 10 pt, for every
    later one the style's 7 pt, so the first one differed from its recipe.
    """
    # Arrange
    import matplotlib
    from matplotlib.figure import Figure

    from figrecipe.styles._style_applier import apply_style_mm

    with matplotlib.rc_context({"xtick.labelsize": 10, "ytick.labelsize": 10}):
        axes = Figure().subplots()
        # Act
        apply_style_mm(axes, {"tick_font_size_pt": 7})
    # Assert
    sizes = [a.get_offset_text().get_fontsize() for a in (axes.xaxis, axes.yaxis)]
    assert sizes == [7, 7]
