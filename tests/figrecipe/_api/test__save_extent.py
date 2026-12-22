"""A caption given to a plot tool is in the saved image, below the chart."""

import asyncio

import matplotlib.pyplot as plt
import numpy as np
import pytest

pytest.importorskip("fastmcp")

CAPTION = "Source: example table 1"
VALUES = [1.07, 1.09, 1.06, 1.08, 1.11]
TOOLS = {
    "plt_bar": {"x": list("ABCDE"), "height": VALUES},
    "plt_line": {"x": [0, 1, 2, 3, 4], "y": VALUES},
    "plt_scatter": {"x": [0, 1, 2, 3, 4], "y": VALUES},
}


def ink_bands(path):
    """Runs of image rows that hold any ink, as (first, last, ink pixels)."""
    image = plt.imread(path)
    ink = (image[..., :3].min(axis=2) < 0.5) & (image[..., 3] > 0.5)
    rows = np.flatnonzero(ink.any(axis=1))
    # Rows less than 1.5 mm apart belong together (300 dpi).
    runs = np.split(rows, np.flatnonzero(np.diff(rows) > 18) + 1)
    return [(r[0], r[-1], int(ink[r[0] : r[-1] + 1].sum())) for r in runs]


def saved(tool, folder, **more):
    from fastmcp import Client

    from figrecipe._mcp.server import mcp

    folder.mkdir()
    arguments = {**TOOLS[tool], **more, "output_path": str(folder / "f.png")}

    async def run():
        async with Client(mcp) as client:
            return (await client.call_tool(tool, arguments)).data

    return asyncio.run(run())


@pytest.mark.parametrize("tool", TOOLS)
def test_the_caption_is_drawn_clear_of_the_chart(tool, tmp_path):
    # Arrange
    plain = saved(tool, tmp_path / "plain")
    chart = ink_bands(plain["image_path"])
    # Act
    captioned = saved(tool, tmp_path / "captioned", caption=CAPTION)
    bands = ink_bands(captioned["image_path"])
    # Assert -- the chart as before, then a gap, then one line of text.
    assert (len(bands), bands[-1][2] > 300) == (len(chart) + 1, True)


@pytest.mark.parametrize("tool", TOOLS)
def test_the_whole_caption_line_fits_in_the_image(tool, tmp_path):
    # Arrange
    captioned = saved(tool, tmp_path / "captioned", caption=CAPTION)
    # Act
    height = plt.imread(captioned["image_path"]).shape[0]
    # Assert
    assert ink_bands(captioned["image_path"])[-1][1] < height - 5


def test_bars_that_a_limit_cuts_stay_clear_of_the_caption(tmp_path):
    # Arrange
    limit = [1.0, 1.15]
    chart = saved("plt_bar", tmp_path / "plain", ylim=limit)
    # Act
    captioned = saved("plt_bar", tmp_path / "captioned", ylim=limit, caption=CAPTION)
    # Assert
    bands = ink_bands(captioned["image_path"])
    assert len(bands) == len(ink_bands(chart["image_path"])) + 1
