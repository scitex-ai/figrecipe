"""write_image opens its target write-only, so Clew never records it as read."""

import os
import sys

_MODES = []


def _hook(event, args):
    if event == "open":
        path, mode = (list(args) + [None, None])[:2]
        _MODES.append((os.path.realpath(str(path)), mode))


sys.addaudithook(_hook)


def _modes_for(target, action):
    _MODES.clear()
    action()
    real = os.path.realpath(str(target))
    return [m for p, m in _MODES if p == real]


def test_overwriting_an_image_opens_it_write_only(tmp_path):
    # Arrange: an existing file, as when a run re-saves a figure
    from PIL import Image

    from figrecipe._utils._write_image import write_image

    out = tmp_path / "fig.png"
    write_image(Image.new("RGB", (4, 4)), out)
    # Act
    modes = _modes_for(out, lambda: write_image(Image.new("RGB", (4, 4)), out))
    # Assert: write-only ("w"/"wb"); never "r" or a read-write "+"
    assert {m.replace("b", "") for m in modes} == {"w"}


def test_written_image_round_trips(tmp_path):
    # Arrange
    from PIL import Image

    from figrecipe._utils._write_image import write_image

    out = tmp_path / "sub" / "fig.png"
    # Act
    write_image(Image.new("RGB", (5, 3), "red"), out)
    # Assert
    assert Image.open(out).size == (5, 3)
