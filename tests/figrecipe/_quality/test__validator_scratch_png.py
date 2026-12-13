"""The reproducibility check's fast scratch PNGs never reach the user's files."""

import matplotlib

matplotlib.use("Agg")
import numpy as np


def _figure():
    import figrecipe as fr

    fig, ax = fr.subplots()
    x = np.linspace(0, 6, 200)
    ax.plot(x, np.sin(x), id="sin")
    ax.scatter(x[::10], np.cos(x[::10]), id="pts")
    return fig


def test_saved_png_is_byte_identical_with_and_without_validation(tmp_path):
    # Arrange
    import figrecipe as fr

    checked, unchecked = tmp_path / "checked.png", tmp_path / "unchecked.png"
    fr.save(_figure(), checked, validate=True, verbose=False)
    # Act
    fr.save(_figure(), unchecked, validate=False, verbose=False)
    # Assert
    assert checked.read_bytes() == unchecked.read_bytes()


def test_validation_still_passes_with_scratch_encoding(tmp_path):
    # Arrange
    import figrecipe as fr

    # Act
    _img, _yml, result = fr.save(_figure(), tmp_path / "fig.png", verbose=False)
    # Assert
    assert result.valid


def test_validation_leaves_scratch_encoding_off(tmp_path):
    # Arrange
    import figrecipe as fr
    from figrecipe._utils._write_image import is_scratch_png_encoding

    # Act
    fr.save(_figure(), tmp_path / "fig.png", verbose=False)
    # Assert
    assert not is_scratch_png_encoding()
