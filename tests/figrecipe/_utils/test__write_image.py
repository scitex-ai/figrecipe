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


def _noisy_image():
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(0)
    arr = (rng.random((60, 80, 3)) * 40).astype("uint8") + 200
    return Image.fromarray(arr)


_OPTIMIZED = {"compress_level": 6, "optimize": True}


def test_scratch_png_has_the_same_pixels(tmp_path):
    # Arrange
    import numpy as np
    from PIL import Image

    from figrecipe._utils._write_image import scratch_png_encoding, write_image

    img = _noisy_image()
    normal, scratch = tmp_path / "normal.png", tmp_path / "scratch.png"
    write_image(img, normal, **_OPTIMIZED)
    # Act
    with scratch_png_encoding():
        write_image(img, scratch, **_OPTIMIZED)
    # Assert: lossless either way
    assert np.array_equal(np.array(Image.open(normal)), np.array(Image.open(scratch)))


def test_scratch_png_uses_fast_compression(tmp_path):
    # Arrange
    from figrecipe._utils._write_image import scratch_png_encoding, write_image

    img = _noisy_image()
    normal, scratch = tmp_path / "normal.png", tmp_path / "scratch.png"
    write_image(img, normal, **_OPTIMIZED)
    # Act
    with scratch_png_encoding():
        write_image(img, scratch, **_OPTIMIZED)
    # Assert: the optimize/compress request was overridden inside the block
    assert scratch.read_bytes() != normal.read_bytes()


def test_png_outside_the_scratch_block_is_unchanged(tmp_path):
    # Arrange: a write after the block must match a write before it
    from figrecipe._utils._write_image import scratch_png_encoding, write_image

    img = _noisy_image()
    before, after = tmp_path / "before.png", tmp_path / "after.png"
    write_image(img, before, **_OPTIMIZED)
    with scratch_png_encoding():
        write_image(img, tmp_path / "scratch.png", **_OPTIMIZED)
    # Act
    write_image(img, after, **_OPTIMIZED)
    # Assert
    assert after.read_bytes() == before.read_bytes()
