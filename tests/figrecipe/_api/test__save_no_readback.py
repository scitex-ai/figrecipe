"""fr.save never reads back the files it writes (image, recipe, data).

Clew's session capture records every file a run opens for reading under the
project root as an input (PEP 578 audit hook on ``open``). Reading the
figure back to crop or validate it made the figure an input of the run that
wrote it. These tests watch the same ``open`` audit events.
"""

import os
import sys

import pytest

_EVENTS = []
_ACTIVE = []


def _hook(event, args):
    if event == "open" and _ACTIVE:
        path, mode, flags = (list(args) + [None, None, None])[:3]
        _EVENTS.append(
            (os.path.realpath(str(path)), mode, flags, os.path.exists(str(path)))
        )


sys.addaudithook(_hook)


def _is_read(mode, flags, existed):
    """A pure read, or a read-write open of a file that already has content.

    Clew hashes such an open as an input (PIL saves with "w+b"); a read-write
    open that creates a new file (an atomic-write temp file) reads nothing.
    """
    if isinstance(mode, str):
        return "r" in mode or ("+" in mode and existed)
    if isinstance(flags, int):
        acc = flags & os.O_ACCMODE
        return acc == os.O_RDONLY or (acc == os.O_RDWR and existed)
    return False


def _reads_under(folder, action):
    root = os.path.realpath(str(folder)) + os.sep
    _EVENTS.clear()
    _ACTIVE.append(True)
    try:
        action()
    finally:
        _ACTIVE.clear()
    return sorted(
        {
            p
            for p, mode, flags, existed in _EVENTS
            if p.startswith(root) and _is_read(mode, flags, existed)
        }
    )


def _figure(constrained=False):
    import numpy as np

    import figrecipe as fr

    fig, ax = fr.subplots(constrained_layout=constrained)
    x = np.linspace(0, 1, 20)
    ax.plot(x, x**2, id="curve")
    return fig


@pytest.mark.parametrize("suffix", [".png", ".svg", ".pdf"])
def test_validated_save_reads_nothing_it_wrote(tmp_path, suffix):
    # Arrange
    import figrecipe as fr

    out = tmp_path / "out"
    fig = _figure()
    # Act
    reads = _reads_under(
        out, lambda: fr.save(fig, out / f"fig{suffix}", validate=True, verbose=False)
    )
    # Assert
    assert reads == []


def test_constrained_layout_save_reads_nothing_it_wrote(tmp_path):
    # Arrange
    import figrecipe as fr

    out = tmp_path / "out"
    fig = _figure(constrained=True)
    # Act
    reads = _reads_under(out, lambda: fr.save(fig, out / "fig.png", verbose=False))
    # Assert
    assert reads == []


def test_saved_png_is_still_cropped_and_written(tmp_path):
    # Arrange
    from PIL import Image

    import figrecipe as fr

    image, _yaml, _ = fr.save(_figure(), tmp_path / "c.png", verbose=False)
    # Act
    size = Image.open(image).size
    # Assert: a real image, cropped below the uncropped canvas size
    assert 0 < size[0] < 2000 and 0 < size[1] < 2000


def test_validation_still_reports_the_result(tmp_path):
    # Arrange
    import figrecipe as fr

    # Act
    _image, _yaml, result = fr.save(_figure(), tmp_path / "v.png", verbose=False)
    # Assert
    assert result is not None and result.valid


@pytest.mark.parametrize("suffix", [".png", ".svg", ".pdf"])
def test_resaving_over_existing_outputs_reads_none_of_them(tmp_path, suffix):
    # Arrange: rebuild a figure whose image, recipe and data already exist
    import figrecipe as fr

    out = tmp_path / "out"
    fr.save(_figure(), out / f"fig{suffix}", verbose=False)
    fig = _figure()
    # Act
    reads = _reads_under(out, lambda: fr.save(fig, out / f"fig{suffix}", verbose=False))
    # Assert
    assert reads == []
