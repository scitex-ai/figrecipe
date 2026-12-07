"""Diagram.save writes its output once and never reads it back.

Clew's session capture records every file a run *opens for reading* under the
project root as an input (PEP 578 audit hook on ``open``). A save that reads
its own output back (to crop or watermark it) therefore made the figure an
input of the run that produced it, hashed before the new bytes landed. These
tests watch the same ``open`` audit events.
"""

import os
import sys

import pytest

_EVENTS = []
_ACTIVE = []


def _hook(event, args):
    if event == "open" and _ACTIVE:
        path, mode, flags = (list(args) + [None, None, None])[:3]
        _EVENTS.append((str(path), mode, flags, os.path.exists(str(path))))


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


def _reads_of(paths, action):
    """Run ``action`` and return the read-opens of any of ``paths``."""
    targets = {os.path.realpath(str(p)) for p in paths}
    _EVENTS.clear()
    _ACTIVE.append(True)
    try:
        action()
    finally:
        _ACTIVE.clear()
    return [
        p
        for p, mode, flags, existed in _EVENTS
        if os.path.realpath(p) in targets and _is_read(mode, flags, existed)
    ]


def _diagram():
    from figrecipe.diagram import Diagram

    d = Diagram(width_mm=60, height_mm=30)
    d.add_box("a", "Editor", x_mm=18, y_mm=15, width_mm=26, height_mm=12)
    d.add_box("b", "Cluster", x_mm=44, y_mm=15, width_mm=26, height_mm=12)
    return d


@pytest.mark.parametrize("suffix", [".png", ".jpg", ".svg", ".pdf"])
def test_diagram_save_never_reads_its_own_output(tmp_path, suffix):
    # Arrange
    out = tmp_path / f"d{suffix}"
    # Act
    reads = _reads_of([out], lambda: _diagram().save(out, save_debug=False))
    # Assert
    assert reads == []


def test_watermarked_save_never_reads_its_output(tmp_path):
    # Arrange
    out = tmp_path / "wm.png"
    # Act
    reads = _reads_of(
        [out], lambda: _diagram().save(out, save_debug=False, watermark=True)
    )
    # Assert
    assert reads == []


def test_debug_image_is_not_read_back_either(tmp_path):
    # Arrange
    out = tmp_path / "dbg.png"
    debug = tmp_path / "dbg_debug.png"
    # Act
    reads = _reads_of([out, debug], lambda: _diagram().save(out, save_debug=True))
    # Assert
    assert reads == []


def test_saved_raster_is_still_cropped_to_its_content(tmp_path):
    # Arrange
    from PIL import Image

    out = _diagram().save(tmp_path / "c.png", save_debug=False, dpi=200)
    # Act
    width_mm = Image.open(out).size[0] / 200 * 25.4
    # Assert: 57 mm of boxes plus 1 mm margins, well under the 60 mm canvas
    assert 50 < width_mm < 60


def test_diagram_output_is_recorded_as_output_only(tmp_path):
    # Arrange
    from figrecipe._serializer._clew import collecting_inputs

    out = tmp_path / "o.png"
    # Act
    with collecting_inputs() as inputs:
        _diagram().save(out, save_debug=False)
    # Assert
    assert os.path.realpath(out) not in inputs


@pytest.mark.parametrize("suffix", [".png", ".svg", ".pdf"])
def test_resaving_over_an_existing_diagram_does_not_read_it(tmp_path, suffix):
    # Arrange: the second save of a run that rebuilds an existing figure
    out = tmp_path / f"again{suffix}"
    _diagram().save(out, save_debug=False)
    # Act
    reads = _reads_of([out], lambda: _diagram().save(out, save_debug=False))
    # Assert
    assert reads == []
