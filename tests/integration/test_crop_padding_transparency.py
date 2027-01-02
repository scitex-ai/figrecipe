"""Raster crop padding preserves transparency sampled at the corners."""

import pytest
from PIL import Image

from figrecipe._utils._crop import crop


def _write_corner_png(source, mode, corner_alpha, color):
    opacities = (0, 128, 255)
    pixels_by_mode = {
        "RGBA": {alpha: (color, color, color, alpha) for alpha in opacities},
        "LA": {alpha: (color, alpha) for alpha in opacities},
        "P": {alpha: index for index, alpha in enumerate(opacities)},
    }
    pixels = pixels_by_mode[mode]
    with Image.new(mode, (7, 5), pixels[255]) as image:
        if mode == "P":
            image.putpalette([color] * 9)
            image.info["transparency"] = bytes(opacities)
        for xy, alpha in zip(((0, 0), (6, 0), (0, 4), (6, 4)), corner_alpha):
            image.putpixel(xy, pixels[alpha])
        image.save(source)


@pytest.mark.parametrize("mode", ["RGBA", "LA", "P"])
@pytest.mark.parametrize(
    ("corner_alpha", "padding_alpha"),
    [
        ((255, 255, 255, 255), 255),
        ((0, 255, 255, 255), 0),
        ((0, 255, 255, 0), 0),
        ((255, 0, 0, 0), 0),
        ((0, 0, 0, 0), 0),
        ((128, 128, 128, 128), 128),
        ((0, 128, 128, 128), 128),
        ((0, 128, 128, 0), 0),
    ],
    ids=[
        "opaque",
        "one-clear",
        "two-clear",
        "three-clear",
        "four-clear",
        "partial",
        "partial-one-clear",
        "partial-two-clear",
    ],
)
def test_extended_crop_preserves_corner_transparency(
    tmp_path, mode, corner_alpha, padding_alpha
):
    # Arrange
    source, output = tmp_path / "source.png", tmp_path / "padded.png"
    color = 42
    _write_corner_png(source, mode, corner_alpha, color)
    with Image.open(source) as image, image.convert("RGBA") as original:
        with Image.new(
            "RGBA", (12, 8), (color, color, color, padding_alpha)
        ) as expected:
            expected.paste(original, (2, 1))
            expected_pixels = expected.tobytes()

    # Act
    crop(source, output_path=output, crop_box=(-2, -1, 10, 7))

    # Assert
    with Image.open(output) as image, image.convert("RGBA") as rgba:
        assert (image.mode, image.size, rgba.tobytes()) == (
            mode,
            (12, 8),
            expected_pixels,
        )
