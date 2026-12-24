"""Captions are wrapped to the measured content width (Latin and CJK)."""

import matplotlib

matplotlib.use("Agg")
import pytest

JA = (
    "NeurIPS 2026 Position paper トラック: 1,070 件中 296 件（27.7%）が"
    "デスクリジェクト（177）または根拠の提出要求（119）を受けた。"
)
EN_LONG = (
    "Position paper track: 296 of 1,070 submissions received a desk rejection or "
    "an evidence request; the remainder is derived from the reported counts."
)


def _figure():
    import figrecipe as fr

    fr.load_style("SCITEX", background="white")
    fig, ax = fr.subplots(axes_width_mm=55, axes_height_mm=40)
    ax.plot([0, 1], [0, 1], id="line")
    return fig


def _saved_width(fig, path):
    from PIL import Image

    import figrecipe as fr

    fr.save(fig, path, validate_error_level="debug", verbose=False)
    with Image.open(path) as img:
        return img.size[0]


@pytest.mark.parametrize("text", [JA, EN_LONG])
def test_caption_does_not_widen_the_figure(tmp_path, text):
    # Arrange
    import figrecipe as fr

    plain = _saved_width(_figure(), tmp_path / "plain.png")
    fig = _figure()
    # Act
    fr.add_figure_caption(fig, text)
    # Assert: the caption fits under the axes (2 px crop tolerance)
    assert _saved_width(fig, tmp_path / "captioned.png") <= plain + 2


def test_every_fitted_line_fits_the_content_width():
    # Arrange
    from figrecipe._captions._band import wrap_caption_lines
    from figrecipe._captions._fit import (
        _text_width_inches,
        content_width_inches,
        fit_caption_lines,
    )

    fig = _figure()
    mpl_fig = fig.fig
    # Act
    lines = fit_caption_lines(mpl_fig, wrap_caption_lines(JA, 80), 8.33)
    # Assert
    renderer = mpl_fig.canvas.get_renderer()
    span = content_width_inches(mpl_fig)
    assert all(_text_width_inches(mpl_fig, renderer, s, 8.33) <= span for s in lines)


def test_fitting_keeps_every_character():
    # Arrange
    from figrecipe._captions._fit import fit_caption_lines

    fig = _figure()
    # Act
    lines = fit_caption_lines(fig.fig, [JA], 8.33)
    # Assert
    assert "".join(lines).replace(" ", "") == JA.replace(" ", "")


def test_lines_that_fit_are_unchanged():
    # Arrange
    from figrecipe._captions._fit import fit_caption_lines

    fig = _figure()
    # Act
    lines = fit_caption_lines(fig.fig, ["Short caption."], 8.33)
    # Assert
    assert lines == ["Short caption."]


def test_no_line_starts_with_closing_punctuation():
    # Arrange
    from figrecipe._captions._fit import fit_caption_lines

    fig = _figure()
    # Act
    lines = fit_caption_lines(fig.fig, [JA * 2], 8.33)
    # Assert
    assert not any(line[0] in "、。）」" for line in lines)


def test_contains_cjk_detects_japanese():
    # Arrange
    from figrecipe._captions._fit import contains_cjk

    # Act
    flags = [contains_cjk("トラック"), contains_cjk("track")]
    # Assert
    assert flags == [True, False]


def test_save_caption_adds_the_caption(tmp_path):
    # Arrange
    import figrecipe as fr

    fig = _figure()
    # Act
    fr.save(fig, tmp_path / "f.png", caption="A caption.", verbose=False)
    # Assert
    assert fig.record.caption == "A caption."


def test_saving_twice_with_the_same_caption_draws_it_once(tmp_path):
    # Arrange
    import figrecipe as fr

    fig = _figure()
    fr.save(fig, tmp_path / "a.png", caption="A caption.", verbose=False)
    n_texts = len(fig.fig.texts)
    # Act
    fr.save(fig, tmp_path / "b.png", caption="A caption.", verbose=False)
    # Assert
    assert len(fig.fig.texts) == n_texts
